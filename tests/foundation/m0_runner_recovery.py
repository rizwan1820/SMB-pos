"""Synthetic populated upgrade and restore on a disposable CI PostgreSQL 17 service."""

import os
import subprocess
import sys
from pathlib import Path

import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory
from psycopg import sql

from app.database.m0_runner_guard import (
    RunnerGuardError, require_runner, runner_url, verify_runner,
)
from tests.foundation.m0_two_tenant_fixture import BUSINESSES


ROOT = Path(__file__).resolve().parents[2]
OLDER = "4e7a9c2b1f6d"
HEAD = "8f1e2d3c4b5a"
TABLES = {"businesses", "roles", "profiles"}
IMAGE = "postgres@sha256:e711be2c7ff64c9eb8883fc87571621be6caa2f943d825a49e5d20ac5b0221d7"


def run(*args: str, timeout: int = 180) -> str:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RunnerGuardError(f"Runner command failed ({args[0]}, exit {result.returncode}); stop and inspect safe job logs")
    return result.stdout


def verify_service() -> None:
    require_runner()
    container = os.getenv("M0_SERVICE_CONTAINER_ID", "")
    if len(container) < 12 or any(c not in "0123456789abcdef" for c in container.lower()):
        raise RunnerGuardError("GitHub service container ID missing")
    image = run("docker", "inspect", "--format", "{{.Config.Image}}", container).strip()
    if image != IMAGE:
        raise RunnerGuardError("Service image digest does not match the approved image")
    # Docker's service port is published only on runner loopback.
    ports = run("docker", "port", container, "5432/tcp")
    if "127.0.0.1:55432" not in ports or "0.0.0.0:" in ports or ":::" in ports:
        raise RunnerGuardError("PostgreSQL service port is not loopback-only")
    with psycopg.connect("host=127.0.0.1 port=55432 dbname=postgres user=postgres sslmode=disable connect_timeout=8") as conn:
        with conn.cursor() as cur:
            cur.execute("""SELECT current_database(), current_user,
                current_setting('server_version_num')::integer, inet_server_port(),
                count(*) FILTER (WHERE datname IN ('m0_upgrade','m0_restore'))
                FROM pg_database WHERE datname=current_database() OR datname IN ('m0_upgrade','m0_restore')
                GROUP BY 1,2,3,4""")
            db, user, version, port, existing = cur.fetchone()
            if (db, user, version // 10000, port, existing) != ("postgres", "postgres", 17, 5432, 0):
                raise RunnerGuardError("Bootstrap target is not an empty PostgreSQL 17 service")
            cur.execute("SELECT count(*) FROM pg_roles WHERE rolname IN ('m0_migrator','m0_runtime')")
            if cur.fetchone()[0]:
                raise RunnerGuardError("Runner roles already exist")
    print("PASS bootstrap: digest-pinned loopback PostgreSQL 17 service; no target databases or roles", flush=True)


def provision() -> None:
    # This is the only superuser phase; the service and empty state were checked first.
    with psycopg.connect("host=127.0.0.1 port=55432 dbname=postgres user=postgres sslmode=disable connect_timeout=8", autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE ROLE m0_migrator LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE")
            cur.execute("CREATE ROLE m0_runtime LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE")
            for name in ("m0_upgrade", "m0_restore"):
                cur.execute(sql.SQL("CREATE DATABASE {} OWNER m0_migrator").format(sql.Identifier(name)))
    for name in ("m0_upgrade", "m0_restore"):
        for role in ("m0_migrator", "m0_runtime"):
            verify_runner(runner_url(name, role), database=name, role=role)
    with psycopg.connect(runner_url("m0_upgrade", "m0_runtime")) as conn:
        with conn.cursor() as cur:
            cur.execute("""SELECT has_database_privilege(current_user,'m0_upgrade','CREATE'),
                has_schema_privilege(current_user,'public','CREATE')""")
            if cur.fetchone() != (False, False):
                raise RunnerGuardError("Runtime role has create privileges")
    print("PASS roles: two databases; migration and non-owner runtime identities and privileges verified", flush=True)


def revision(database: str) -> str | None:
    verify_runner(runner_url(database), database=database, role="m0_migrator")
    with psycopg.connect(runner_url(database)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.alembic_version')")
            if cur.fetchone()[0] is None:
                return None
            cur.execute("SELECT version_num FROM public.alembic_version")
            return cur.fetchone()[0]


def migrate(target: str, expected: str | None) -> None:
    if revision("m0_upgrade") != expected:
        raise RunnerGuardError("Pre-migration revision mismatch")
    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = "m0_upgrade"
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", target],
                            cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    if result.returncode or revision("m0_upgrade") != target:
        raise RunnerGuardError(f"Migration to {target} failed or revision mismatched; stop")


def seed_older() -> None:
    if revision("m0_upgrade") != OLDER:
        raise RunnerGuardError("Synthetic insert requires older revision")
    verify_runner(runner_url("m0_upgrade"), database="m0_upgrade", role="m0_migrator")
    with psycopg.connect(runner_url("m0_upgrade")) as conn:
        with conn.cursor() as cur:
            for business_id, name, role_id, profile_id in BUSINESSES:
                cur.execute("INSERT INTO businesses (id,name,status,currency) VALUES (%s,%s,'active','PKR')",
                            (business_id, name))
                cur.execute("INSERT INTO roles (id,name,business_id) VALUES (%s,'M0 cashier',%s)",
                            (role_id, business_id))
                cur.execute("INSERT INTO profiles (id,name,business_id,role_id,status) VALUES (%s,'M0 user',%s,%s,'active')",
                            (profile_id, business_id, role_id))
        conn.commit()
    verify_data("m0_upgrade", OLDER)
    print("PASS older revision: two synthetic tenants with related roles and profiles", flush=True)


def verify_data(database: str, expected_revision: str) -> None:
    verify_runner(runner_url(database), database=database, role="m0_migrator")
    with psycopg.connect(runner_url(database)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM alembic_version")
            if cur.fetchone()[0] != expected_revision:
                raise RunnerGuardError("Recorded revision mismatch")
            cur.execute("""SELECT table_name FROM information_schema.tables
                WHERE table_schema='public' AND table_type='BASE TABLE'""")
            names = {row[0] for row in cur.fetchall()}
            if not TABLES.issubset(names) or (expected_revision == HEAD and len(names) != 21):
                raise RunnerGuardError("Schema table inventory mismatch")
            for name in names - {"alembic_version"}:
                cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(name)))
                expected_count = 2 if name in TABLES else 0
                if cur.fetchone()[0] != expected_count:
                    raise RunnerGuardError("Synthetic row count mismatch")
            cur.execute("""SELECT b.id,b.currency,r.id,p.id,p.role_id
                FROM businesses b JOIN roles r ON r.business_id=b.id
                JOIN profiles p ON p.business_id=b.id AND p.role_id=r.id ORDER BY b.id""")
            rows = cur.fetchall()
            expected = {(b, r, p) for b, _, r, p in BUSINESSES}
            if len(rows) != 2 or {(b, r, p) for b, currency, r, p, linked in rows if currency == 'PKR' and linked == r} != expected:
                raise RunnerGuardError("Synthetic tenant relationships mismatch")


def backup_restore(container: str) -> None:
    if revision("m0_restore") is not None:
        raise RunnerGuardError("Restore target is not empty")
    # Backup remains inside the disposable service; never upload it as an artifact.
    run("docker", "exec", container, "pg_dump", "-U", "m0_migrator", "-d", "m0_upgrade",
        "--format=custom", "--no-owner", "--no-acl", "--file=/tmp/m0-synthetic.dump")
    listing = run("docker", "exec", container, "pg_restore", "--list", "/tmp/m0-synthetic.dump")
    if "TABLE DATA public businesses" not in listing:
        raise RunnerGuardError("Synthetic dump listing is incomplete")
    run("docker", "exec", container, "pg_restore", "-U", "m0_migrator", "-d", "m0_restore",
        "--exit-on-error", "--clean", "--if-exists", "--no-owner", "--no-acl", "/tmp/m0-synthetic.dump")
    verify_data("m0_restore", HEAD)
    print("PASS restore: second disposable database has head, expected tables, rows and references", flush=True)


def main() -> int:
    verify_service()
    provision()
    scripts = ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini")))
    revisions = list(reversed(list(scripts.iterate_revisions(HEAD, "base"))))
    if len(revisions) != 20 or revisions[16].revision != OLDER or revisions[-1].revision != HEAD:
        raise RunnerGuardError("Inspected revision chain changed")
    previous = None
    for item in revisions[:17]:
        migrate(item.revision, previous)
        previous = item.revision
    seed_older()
    for item in revisions[17:]:
        migrate(item.revision, previous)
        previous = item.revision
        print(f"PASS upgrade {item.revision}: revision verified", flush=True)
    verify_data("m0_upgrade", HEAD)
    print("PASS populated upgrade: head schema and two tenant relationships preserved", flush=True)
    backup_restore(os.environ["M0_SERVICE_CONTAINER_ID"])
    print("LIMIT: standard PostgreSQL does not verify Supabase managed restore, pooler or Auth behavior", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RunnerGuardError as exc:
        print(f"FAIL M0.4: {exc}", flush=True)
        raise SystemExit(1)
