"""Apply only the inspected M1.1 security revision to SMB-POS-TEST."""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection


OLD_HEAD = "8f1e2d3c4b5a"
NEW_HEAD = "a61b2c3d4e5f"
ROOT = Path(__file__).resolve().parents[2]


def read_state(raw_url: str) -> str:
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            identity = conn.execute(text("SELECT current_database(), current_user, current_setting('server_version')")).one()
            if identity[0] != "postgres" or identity[1] != "smb_pos_m0_migrator" or not identity[2].startswith("17."):
                raise RuntimeError("Disposable migration target mismatch")
            revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()
            if revision == NEW_HEAD:
                tables = conn.execute(text("""
                    SELECT relname, relrowsecurity, pg_get_userbyid(relowner)
                    FROM pg_class WHERE oid IN (
                        'public.revoked_access_tokens'::regclass,
                        'public.platform_admin_access_events'::regclass)
                """)).all()
                if len(tables) != 2 or any(not row[1] or row[2] != "smb_pos_m0_migrator" for row in tables):
                    raise RuntimeError("Security table owner or RLS mismatch")
                policies = conn.execute(text("""
                    SELECT count(*) FROM pg_policies
                    WHERE schemaname='public' AND policyname IN
                    ('revoked_token_read','revoked_token_insert','platform_access_insert')
                """)).scalar_one()
                if policies != 3:
                    raise RuntimeError("Security policy inventory mismatch")
                triggers = conn.execute(text("""
                    SELECT count(*) FROM pg_trigger
                    WHERE tgname IN ('revoked_access_tokens_immutable',
                                     'platform_admin_access_events_immutable') AND NOT tgisinternal
                """)).scalar_one()
                if triggers != 2:
                    raise RuntimeError("Security append-only triggers missing")
            conn.rollback()
            return revision
    finally:
        engine.dispose()


def main() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    before = read_state(raw_url)
    if before != OLD_HEAD:
        raise RuntimeError(f"Expected pre-migration head {OLD_HEAD}; found {before}")
    env = os.environ.copy()
    env["M0_TEST_MODE"] = "1"
    completed = subprocess.run([sys.executable, "-m", "alembic", "upgrade", NEW_HEAD],
                               cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    if completed.returncode:
        raise RuntimeError(f"Alembic failed with exit {completed.returncode}; inspect state before retry")
    after = read_state(raw_url)
    if after != NEW_HEAD:
        raise RuntimeError("Recorded security revision mismatch")
    print(f"PASS: guarded SMB-POS-TEST upgrade {before} -> {after}, two RLS security tables, three policies and two immutable triggers")


if __name__ == "__main__":
    main()
