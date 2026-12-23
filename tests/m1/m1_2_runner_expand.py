"""Disposable CI rehearsal for the M1.2 tenant-key expand revision and restore."""

import os
import subprocess
import sys

import psycopg

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation import m0_runner_recovery as m0
from tests.m1 import m1_runner_migration as m1
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from migrations.versions.b72c3d4e5f60_tenant_consistent_keys import CHILD_PARENTS, LINKS


HEAD = "b72c3d4e5f60"


def upgrade(database: str, expected: str) -> None:
    if m0.revision(database) != expected:
        raise RunnerGuardError("M1.2 pre-upgrade revision mismatch")
    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = database
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", HEAD],
                            cwd=m0.ROOT, env=env, capture_output=True, timeout=180)
    if result.returncode or m0.revision(database) != HEAD:
        raise RunnerGuardError("M1.2 expand failed or revision mismatched")


def verify(database: str, populated: bool) -> None:
    verify_runner(runner_url(database), database=database, role="m0_migrator")
    with psycopg.connect(runner_url(database)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM public.alembic_version")
            if cur.fetchone() != (HEAD,):
                raise RunnerGuardError("Restored M1.2 revision mismatch")
            for table in ("businesses", "roles", "profiles"):
                cur.execute(f"SELECT count(*) FROM public.{table}")
                if cur.fetchone() != (2 if populated else 0,):
                    raise RunnerGuardError(f"Synthetic rows changed in {table}")
            cur.execute("""SELECT b.id,r.id,p.id FROM public.businesses b
                JOIN public.roles r ON r.business_id=b.id
                JOIN public.profiles p ON p.business_id=b.id AND p.role_id=r.id""")
            actual = set(cur.fetchall())
            expected = {(business_id, role_id, profile_id)
                        for business_id, _, role_id, profile_id in BUSINESSES} if populated else set()
            if actual != expected:
                raise RunnerGuardError("Tenant fixture relationships changed")
            cur.execute("""SELECT conname, pg_get_constraintdef(oid)
                FROM pg_constraint WHERE contype='f' AND conname LIKE 'fk_%_business_%'""")
            definitions = dict(cur.fetchall())
            if len(definitions) != 27:
                raise RunnerGuardError("Tenant-consistent FK inventory mismatch")
            for child, key, parent in CHILD_PARENTS + LINKS:
                definition = definitions.get(f"fk_{child}_business_{key}", "")
                expected_fk = f"FOREIGN KEY (business_id, {key}) REFERENCES {parent}(business_id, id)"
                if expected_fk not in definition:
                    raise RunnerGuardError(f"Tenant-consistent FK definition mismatch: {child}.{key}")
            cur.execute("""SELECT count(*) FROM information_schema.columns
                WHERE table_schema='public' AND column_name='business_id'
                AND table_name IN ('role_permissions','product_suppliers','order_items',
                                   'stock_receipt_items','return_items')""")
            if cur.fetchone() != (5,):
                raise RunnerGuardError("Indirect child tenant key missing")
            cur.execute("""SELECT count(*) FROM information_schema.tables
                WHERE table_schema='public' AND table_type='BASE TABLE'""")
            if cur.fetchone() != (23,):
                raise RunnerGuardError("M1.2 table inventory changed")
            conn.rollback()
    verify_runner(runner_url(database, "m0_runtime"), database=database, role="m0_runtime")
    with psycopg.connect(runner_url(database, "m0_runtime")) as conn:
        with conn.cursor() as cur:
            cur.execute("""SELECT has_table_privilege(current_user,'public.profiles','INSERT'),
                has_table_privilege(current_user,'public.role_permissions','UPDATE'),
                has_table_privilege(current_user,'public.orders','DELETE')""")
            if cur.fetchone() != (False, False, False):
                raise RunnerGuardError("Expand revision broadened runtime DML")
            conn.rollback()


def main() -> None:
    m0.verify_service()
    m0.provision()
    if os.getenv("M1_2_FRESH") == "1":
        env = os.environ.copy()
        env["M0_RUNNER_DATABASE"] = "m0_upgrade"
        result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", HEAD],
                                cwd=m0.ROOT, env=env, capture_output=True, timeout=180)
        if result.returncode or m0.revision("m0_upgrade") != HEAD:
            raise RunnerGuardError("M1.2 fresh install failed")
        verify("m0_upgrade", populated=False)
        print("PASS M1.2 expand: fresh install reaches tenant-key head", flush=True)
        return
    for item in reversed(list(m0.ScriptDirectory.from_config(m0.Config(str(m0.ROOT / "alembic.ini"))).iterate_revisions(m0.OLDER, "base"))):
        m0.migrate(item.revision, m0.revision("m0_upgrade"))
    m0.seed_older()
    for item in reversed(list(m0.ScriptDirectory.from_config(m0.Config(str(m0.ROOT / "alembic.ini"))).iterate_revisions(m0.HEAD, m0.OLDER))):
        m0.migrate(item.revision, m0.revision("m0_upgrade"))
    m1.upgrade("m0_upgrade", m0.HEAD)
    upgrade("m0_upgrade", m1.HEAD)
    verify("m0_upgrade", populated=True)
    container = os.environ["M0_SERVICE_CONTAINER_ID"]
    if m0.revision("m0_restore") is not None:
        raise RunnerGuardError("Restore target is not empty")
    m0.run("docker", "exec", container, "pg_dump", "-U", "m0_migrator", "-d", "m0_upgrade",
           "--format=custom", "--no-owner", "--no-acl", "--file=/tmp/m1-2-synthetic.dump")
    listing = m0.run("docker", "exec", container, "pg_restore", "--list", "/tmp/m1-2-synthetic.dump")
    if "TABLE DATA public businesses" not in listing:
        raise RunnerGuardError("M1.2 archive listing missing tenant fixture")
    m0.run("docker", "exec", container, "pg_restore", "-U", "m0_migrator", "-d", "m0_restore",
           "--exit-on-error", "--no-owner", "--no-acl", "/tmp/m1-2-synthetic.dump")
    verify("m0_restore", populated=True)
    print("PASS M1.2 expand: populated upgrade and isolated restore preserve tenant keys and fixture", flush=True)


if __name__ == "__main__":
    try:
        main()
    except RunnerGuardError as exc:
        print(f"FAIL M1.2 disposable expand/restore: {exc}", flush=True)
        raise SystemExit(1)
