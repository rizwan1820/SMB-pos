"""REV-003 fresh installation verification on disposable CI PostgreSQL."""

import os
import subprocess
import sys

import psycopg

from app.database.m0_runner_guard import (
    require_runner,
    runner_url,
    verify_runner,
)
from tests.foundation.m0_runner_recovery import (
    verify_service,
    provision,
    revision,
)

from tests.m1 import m1_2_runner_enforcement as rls

HEAD = "1b2c3d4e5f60"
DATABASE = "m0_upgrade"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require_runner()
    rls.build_schema(populated=False)

    require(
        revision(DATABASE) == rls.HEAD,
        "Restricted runtime foundation revision mismatch",
    )

    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = DATABASE

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", HEAD],
        env=env,
        check=True,
        timeout=300,
    )

    require(
        revision(DATABASE) == HEAD,
        "Migration revision mismatch",
    )

    print("PASS: Complete migration chain")

    url = runner_url(DATABASE)
    verify_runner(url, database=DATABASE, role="m0_migrator")

    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class
                WHERE relnamespace = 'public'::regnamespace
                  AND relkind = 'r'
            """)

            tables = {
                name: (enabled, forced)
                for name, enabled, forced in cur.fetchall()
            }

            required = {
                "products", "categories", "brands", "units",
                "sizes", "colours", "businesses",
                "inventory_movements", "posting_requests",
                "product_sku_counters", "invoice_counters",
                "alembic_version",
            }

            require(
                required.issubset(tables),
                "Required tables missing",
            )

            require(
                all(
                    flags[0]
                    for name, flags in tables.items()
                    if name != "alembic_version"
                ),
                "Application table without RLS",
            )

            for name in (
                "posting_requests",
                "product_sku_counters",
                "invoice_counters",
            ):
                require(
                    tables[name] == (True, True),
                    f"Forced RLS missing: {name}",
                )

            cur.execute("""
                SELECT count(*) FROM pg_constraint
                WHERE connamespace = 'public'::regnamespace
                  AND NOT convalidated
            """)

            require(
                cur.fetchone()[0] == 0,
                "Unvalidated constraints",
            )

            cur.execute("""
                SELECT count(*)
                FROM pg_trigger
                WHERE tgrelid = 'public.inventory_movements'::regclass
                  AND tgname = 'require_opening_snapshot_insert'
                  AND tgenabled = 'O'
                  AND NOT tgisinternal
            """)

            require(
                cur.fetchone()[0] == 1,
                "Opening snapshot trigger missing",
            )

            cur.execute("""
                SELECT count(*)
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'businesses'
                  AND column_name = 'timezone'
                  AND is_nullable = 'NO'
            """)

            require(
                cur.fetchone()[0] == 1,
                "Business timezone missing",
            )

    print("PASS: Catalogue schema, RLS and opening enforcement")

    runtime = runner_url(DATABASE, "m0_runtime")

    verify_runner(
        runtime,
        database=DATABASE,
        role="m0_runtime",
    )

    with psycopg.connect(runtime) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    has_database_privilege(
                        current_user, current_database(), 'CREATE'
                    ),
                    has_schema_privilege(
                        current_user, 'public', 'CREATE'
                    ),
                    pg_has_role(
                        current_user, 'm0_migrator', 'MEMBER'
                    )
            """)

            require(
                cur.fetchone() == (False, False, False),
                "Unsafe runtime privileges",
            )

            for table in (
                "products",
                "brands",
                "units",
                "sizes",
                "colours",
                "inventory_movements",
                "posting_requests",
            ):
                cur.execute(
                    "SELECT count(*) FROM public." + table
                )
                require(
                    cur.fetchone()[0] == 0,
                    f"Unexpected fresh-install rows: {table}",
                )

    print("PASS: Restricted runtime verification")
    print("PASS: REV-003 fresh installation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
