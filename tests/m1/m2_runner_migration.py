"""Fresh, populated and deliberately incompatible M2 upgrade cases on disposable PG17."""
import os
import subprocess
import sys

import psycopg

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation import m0_runner_recovery as m0
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1 import m1_2_runner_enforcement as rls
from tests.m1 import m1_3_runner_admin as admin
from tests.m1 import m1_3_runner_invitations as invitations


HEAD = "f160718293a4"
PERFORMANCE_HEAD = "f2718293a4b5"


def verify_performance_indexes():
    expected = {
        "ix_inventory_movements_business_product_cover":
            ("inventory_movements", "(business_id, product_id) INCLUDE (quantity)"),
        "ix_orders_business_created_at":
            ("orders", "(business_id, created_at DESC) INCLUDE (id)"),
    }

    def migrate(action, revision):
        subprocess.run(
            [sys.executable, "-m", "alembic", action, revision],
            cwd=m0.ROOT,
            env={**os.environ, "M0_RUNNER_DATABASE": "m0_upgrade"},
            check=True, timeout=180,
        )
        if m0.revision("m0_upgrade") != revision:
            raise RunnerGuardError("Unexpected performance migration revision")

    def check_indexes(present):
        with psycopg.connect(runner_url("m0_upgrade")) as conn:
            for name, (table, definition) in expected.items():
                rows = conn.execute("""
                    SELECT i.indisvalid, i.indisready,
                           t.relname, pg_get_indexdef(i.indexrelid)
                    FROM pg_index i
                    JOIN pg_class c ON c.oid = i.indexrelid
                    JOIN pg_class t ON t.oid = i.indrelid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public' AND c.relname = %s
                """, (name,)).fetchall()

                if not present:
                    if rows:
                        raise RunnerGuardError("Index downgrade failed")
                elif (
                    len(rows) != 1
                    or rows[0][:3] != (True, True, table)
                    or definition not in rows[0][3]
                ):
                    raise RunnerGuardError("Invalid performance index")

    migrate("upgrade", PERFORMANCE_HEAD)
    check_indexes(True)

    migrate("downgrade", HEAD)
    check_indexes(False)

    migrate("upgrade", PERFORMANCE_HEAD)
    check_indexes(True)

    print("PASS: Performance index upgrade, downgrade and re-upgrade")


def main():
    mode = os.environ["M2_MIGRATION_CASE"]
    if mode not in {"fresh", "populated", "malformed"}:
        raise RunnerGuardError("Unknown M2 rehearsal case")
    m0.verify_service()
    if mode == "fresh":
        m0.provision()
        before = None
    else:
        rls.build_schema(populated=True)
        rls.seed(populated=True, canonical_invoice_numbers=mode == "populated")
        admin.migrate()
        admin.seed_owners("m0_upgrade")
        invitations.migrate()
        before = invitations.HEAD
    verify_runner(runner_url("m0_upgrade"), database="m0_upgrade", role="m0_migrator")
    if m0.revision("m0_upgrade") != before:
        raise RunnerGuardError("Unexpected M2 starting revision")
    if mode == "populated":
        # Rehearse actual recovery of the pre-cutover fixture.
        invitations.restore_and_check()
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", HEAD], cwd=m0.ROOT,
        env={**os.environ, "M0_RUNNER_DATABASE": "m0_upgrade"},
        capture_output=True, text=True, timeout=180,
    )
    if mode == "malformed":
        if (result.returncode == 0 or "Historical invoice prefix or suffix requires mapping" not in result.stderr
                or m0.revision("m0_upgrade") != before):
            raise RunnerGuardError("Malformed legacy history did not stop migration atomically")
        print("PASS: malformed historical invoice rejected at unchanged revision")
        return
    if result.returncode or m0.revision("m0_upgrade") != HEAD:
        raise RunnerGuardError("Financial migration failed")

    with psycopg.connect(runner_url("m0_upgrade")) as conn:
        flags = conn.execute("""SELECT relrowsecurity, relforcerowsecurity FROM pg_class
            WHERE oid IN ('public.posting_requests'::regclass,'public.invoice_counters'::regclass)""").fetchall()
        if flags != [(True, True)] * 2:
            raise RunnerGuardError("Financial tables missing forced RLS")
    if mode == "populated":
        runtime = runner_url("m0_upgrade", "m0_runtime")
        verify_runner(runtime, database="m0_upgrade", role="m0_runtime")
        with psycopg.connect(runtime) as conn:
            for business, _, _, profile in BUSINESSES:
                with conn.transaction():
                    conn.execute("SELECT set_config('app.actor_id',%s,true),set_config('app.business_id',%s,true)",
                                 (str(profile), str(business)))
                    row = conn.execute("SELECT last_value FROM invoice_counters").fetchall()
                    if row != [(41,)]:
                        raise RunnerGuardError("Historical invoice counter seed/tenant isolation mismatch")
                    grants = conn.execute("""SELECT r.is_owner FROM role_permissions rp
                        JOIN roles r ON r.business_id=rp.business_id AND r.id=rp.role_id
                        JOIN permissions p ON p.id=rp.permission_id WHERE p.name='pos.checkout'""").fetchall()
                    if grants != [(True,)]:
                        raise RunnerGuardError("Initial checkout permission scope mismatch")
    verify_performance_indexes()

    if mode == "populated":
        from tests.m1.rev003_runner_migration import HEAD as CURRENT_HEAD

        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", CURRENT_HEAD],
            cwd=m0.ROOT,
            env={**os.environ, "M0_RUNNER_DATABASE": "m0_upgrade"},
            check=True,
            timeout=300,
        )

        if m0.revision("m0_upgrade") != CURRENT_HEAD:
            raise RunnerGuardError("Current financial service schema mismatch")

        subprocess.run(
            [sys.executable, "-m", "tests.m1.m2_runner_financial"],
            cwd=m0.ROOT,
            env={**os.environ, "M0_RUNNER_DATABASE": "m0_upgrade"},
            check=True,
            timeout=300,
        )
    print(f"PASS M2 {mode} migration")


if __name__ == "__main__":
    main()
