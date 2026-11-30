"""Guarded logical backup of synthetic public data in SMB-POS-TEST only."""

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from psycopg import sql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.base import Base
from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
import app.models  # noqa: F401


ROOT = Path(__file__).resolve().parents[2]
BIN = Path(r"C:\Program Files\PostgreSQL\17\bin")
BACKUPS = ROOT / "tests" / "foundation" / ".m0-backups"


def main() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    if verify_connection(raw_url, "smb_pos_m0_migrator")["version"] != "17.12":
        raise M0GuardError("Backup target PostgreSQL patch version changed")
    url = make_url(raw_url)
    engine = create_engine(url.set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "8f1e2d3c4b5a":
                raise M0GuardError("Backup target is not at inspected head")
            names = set(Base.metadata.tables)
            rows = conn.execute(text("""SELECT c.relname FROM pg_class c
                JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind='r'""")).scalars().all()
            if set(rows) != names | {"alembic_version"}:
                raise M0GuardError("Unexpected public tables; backup stopped")
            with conn.connection.driver_connection.cursor() as cursor:
                for name in sorted(names):
                    cursor.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier("public", name)))
                    count = cursor.fetchone()[0]
                    expected = 2 if name in {"businesses", "roles", "profiles"} else 0
                    if count != expected:
                        raise M0GuardError("Unexpected public table row count; backup stopped")
            conn.rollback()
    finally:
        engine.dispose()

    dump = BIN / "pg_dump.exe"
    restore = BIN / "pg_restore.exe"
    if not dump.is_file() or not restore.is_file():
        raise M0GuardError("PostgreSQL 17 client backup tools missing")
    BACKUPS.mkdir(parents=True, exist_ok=True)
    output = BACKUPS / f"smb-pos-test-public-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.dump"
    process_env = os.environ.copy()
    for key in ("PGSERVICE", "PGSERVICEFILE", "PGPASSFILE", "PGOPTIONS"):
        process_env.pop(key, None)
    process_env.update({"PGHOST": url.host or "", "PGPORT": str(url.port),
                        "PGUSER": url.username or "", "PGDATABASE": "postgres",
                        "PGPASSWORD": url.password or "", "PGSSLMODE": "require"})
    completed = subprocess.run([str(dump), "--no-password", "--format=custom",
                                "--schema=public", "--no-owner", "--no-acl",
                                f"--file={output}"], env=process_env, capture_output=True, timeout=180)
    if completed.returncode:
        output.unlink(missing_ok=True)
        raise M0GuardError(f"Synthetic pg_dump failed (exit {completed.returncode}); no archive kept")
    listed = subprocess.run([str(restore), "--list", str(output)], capture_output=True, timeout=30)
    if listed.returncode or b"TABLE DATA public businesses" not in listed.stdout:
        raise M0GuardError("Dump archive listing failed or synthetic business data missing")
    print(f"PASS: guarded synthetic public dump created and archive listed; {output.stat().st_size} bytes; restore NOT RUN")


if __name__ == "__main__":
    main()
