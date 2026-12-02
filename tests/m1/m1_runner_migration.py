"""Fresh and populated M1.1 upgrade on the disposable CI PostgreSQL 17 service."""

import os
import subprocess
import sys

import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation import m0_runner_recovery as m0


HEAD = "a61b2c3d4e5f"


def upgrade(database: str, expected: str | None) -> None:
    verify_runner(runner_url(database), database=database, role="m0_migrator")
    if m0.revision(database) != expected:
        raise RunnerGuardError("M1.1 pre-upgrade revision mismatch")
    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = database
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", HEAD],
        cwd=m0.ROOT, env=env, capture_output=True, text=True, timeout=180,
    )
    if result.returncode or m0.revision(database) != HEAD:
        raise RunnerGuardError("M1.1 migration failed or revision mismatched")


def verify(database: str, populated: bool) -> None:
    verify_runner(runner_url(database), database=database, role="m0_migrator")
    with psycopg.connect(runner_url(database)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'")
            if cur.fetchone()[0] != 23:
                raise RunnerGuardError("M1.1 table count mismatch")
            for table in ("revoked_access_tokens", "platform_admin_access_events"):
                cur.execute("SELECT relrowsecurity FROM pg_class WHERE oid=to_regclass(%s)", (f"public.{table}",))
                if cur.fetchone() != (True,):
                    raise RunnerGuardError("Security table RLS missing")
                cur.execute("SELECT count(*) FROM pg_trigger WHERE tgrelid=to_regclass(%s) AND NOT tgisinternal", (f"public.{table}",))
                if cur.fetchone()[0] != 1:
                    raise RunnerGuardError("Security history trigger missing")
            for table in ("businesses", "roles", "profiles"):
                cur.execute(f"SELECT count(*) FROM {table}")
                if cur.fetchone()[0] != (2 if populated else 0):
                    raise RunnerGuardError("Synthetic population changed")
            conn.rollback()
    verify_runner(runner_url(database, "m0_runtime"), database=database, role="m0_runtime")
    with psycopg.connect(runner_url(database, "m0_runtime")) as conn:
        with conn.cursor() as cur:
            for table in ("revoked_access_tokens", "platform_admin_access_events"):
                cur.execute("SELECT has_table_privilege(current_user,%s,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE')", (f"public.{table}",))
                if cur.fetchone()[0]:
                    raise RunnerGuardError("M1.1 security table has unintended runtime grant")
            conn.rollback()


def main() -> None:
    m0.verify_service()
    m0.provision()
    # First database: build the prior M0 head, seed only approved synthetic IDs,
    # then upgrade the populated schema. Second database: clean fresh install.
    scripts = ScriptDirectory.from_config(Config(str(m0.ROOT / "alembic.ini")))
    for revision in reversed(list(scripts.iterate_revisions(m0.OLDER, "base"))):
        m0.migrate(revision.revision, m0.revision("m0_upgrade"))
    m0.seed_older()
    for revision in reversed(list(scripts.iterate_revisions(m0.HEAD, m0.OLDER))):
        m0.migrate(revision.revision, m0.revision("m0_upgrade"))
    upgrade("m0_upgrade", m0.HEAD)
    verify("m0_upgrade", populated=True)
    print("PASS M1.1 populated upgrade: synthetic tenants and security objects verified", flush=True)
    upgrade("m0_restore", None)
    verify("m0_restore", populated=False)
    print("PASS M1.1 fresh install: security objects and restricted runtime verified", flush=True)


if __name__ == "__main__":
    try:
        main()
    except RunnerGuardError as exc:
        print(f"FAIL M1.1 disposable migration: {exc}", flush=True)
        raise SystemExit(1)
