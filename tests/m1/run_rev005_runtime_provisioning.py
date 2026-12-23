from tests.m1.rev005_runner_safety import secure_password, new_report_path, safe_error
"""Restore historical runtime grants in the disposable REV005 fresh database."""

from pathlib import Path

import psycopg
from psycopg import sql

DATABASE = "smb_pos_rev005_fresh"
MIGRATOR = "smb_pos_m0_migrator"
RUNTIME = "smb_pos_m0_runtime"
HEAD = "34e5ab9c7d21"

READ_WRITE = (
    "categories", "customers", "inventory_movements",
    "invoices", "order_items", "orders", "payments",
    "product_suppliers", "products", "refunds",
    "return_items", "returns", "stock_receipt_items",
    "stock_receipts", "suppliers", "revoked_access_tokens",
)

READ_ONLY = (
    "businesses", "permissions", "profiles",
    "role_permissions", "roles",
)

EDITABLE = {
    "businesses": ("id",),
    "categories": ("name", "status"),
    "customers": (
        "address", "customer_type", "email", "name",
        "notes", "phone", "status", "updated_at",
    ),
    "order_items": ("id",),
    "orders": ("id",),
    "products": (
        "barcode", "category_id", "cost_price",
        "low_stock_threshold", "name", "selling_price",
        "sku", "status", "tax_rate", "updated_at",
    ),
    "suppliers": (
        "address", "contact_person", "email", "name",
        "notes", "phone", "status", "updated_at",
    ),
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def privileges(conn):
    result = set()

    rows = conn.execute("""
        SELECT c.oid,c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public'
          AND c.relkind IN ('r','p')
    """).fetchall()

    for oid, table in rows:
        for privilege in (
            "SELECT", "INSERT", "UPDATE", "DELETE",
            "TRUNCATE", "REFERENCES", "TRIGGER"
        ):
            allowed = conn.execute(
                "SELECT has_table_privilege(%s,%s::oid,%s)",
                (RUNTIME, oid, privilege),
            ).fetchone()[0]

            if allowed:
                result.add(("TABLE", table, privilege))

        columns = conn.execute("""
            SELECT attname FROM pg_attribute
            WHERE attrelid=%s AND attnum>0
              AND NOT attisdropped
        """, (oid,)).fetchall()

        for (column,) in columns:
            for privilege in (
                "SELECT", "INSERT", "UPDATE", "REFERENCES"
            ):
                if ("TABLE", table, privilege) in result:
                    continue

                allowed = conn.execute(
                    "SELECT has_column_privilege(%s,%s::oid,%s,%s)",
                    (RUNTIME, oid, column, privilege),
                ).fetchone()[0]

                if allowed:
                    result.add(
                        ("COLUMN", table, privilege, column)
                    )

    return result


def expected_grants():
    grants = set()

    for table in READ_WRITE:
        for privilege in ("SELECT", "INSERT"):
            grants.add(("TABLE", table, privilege))

    for table in READ_ONLY:
        grants.add(("TABLE", table, "SELECT"))

    grants.add(
        ("TABLE", "platform_admin_access_events", "INSERT")
    )

    for table, columns in EDITABLE.items():
        for column in columns:
            grants.add(("COLUMN", table, "UPDATE", column))

    return grants


def main():
    password = secure_password("Local migrator password: ")

    report = (
        Path.home() / "Desktop" / "REV-005"
        / "REV-005-runtime-provisioning-execution.txt"
    )

    report = new_report_path(report)
    failed = False

    with report.open("x", encoding="utf-8") as log:
        try:
            with psycopg.connect(
                host="127.0.0.1",
                port=55433,
                dbname=DATABASE,
                user=MIGRATOR,
                password=password,
                sslmode="disable",
                connect_timeout=5,
            ) as conn:

                identity = conn.execute("""
                    SELECT current_database(),current_user,
                           session_user,host(inet_server_addr()),
                           inet_server_port(),
                           current_setting('server_version_num')::integer,
                           pg_get_userbyid(datdba)
                    FROM pg_database
                    WHERE datname=current_database()
                """).fetchone()

                require(
                    identity[:5] == (
                        DATABASE, MIGRATOR, MIGRATOR,
                        "127.0.0.1", 55433
                    )
                    and identity[5] // 10000 == 17
                    and identity[6] == MIGRATOR,
                    "Database identity mismatch",
                )

                for role in (MIGRATOR, RUNTIME):
                    flags = conn.execute("""
                        SELECT rolsuper,rolbypassrls,
                               rolcreatedb,rolcreaterole,
                               rolreplication
                        FROM pg_roles WHERE rolname=%s
                    """, (role,)).fetchone()

                    require(
                        flags == (False,) * 5,
                        "Unexpected privileged role",
                    )

                require(
                    conn.execute("""
                        SELECT pg_has_role(%s,%s,'MEMBER'),
                               has_schema_privilege(%s,'public','CREATE'),
                               has_database_privilege(%s,current_database(),'CREATE')
                    """, (RUNTIME, MIGRATOR, RUNTIME, RUNTIME)
                    ).fetchone() == (False, False, False),
                    "Unsafe runtime privileges",
                )

                require(
                    conn.execute(
                        "SELECT version_num FROM public.alembic_version"
                    ).fetchall() == [(HEAD,)],
                    "Unexpected migration revision",
                )

                require(
                    conn.execute(
                        "SELECT count(*) FROM public.businesses"
                    ).fetchone()[0] == 0,
                    "Fresh database is not empty",
                )

                conn.execute("SET LOCAL lock_timeout='5s'")
                conn.execute("SET LOCAL statement_timeout='30s'")

                before = privileges(conn)
                approved = expected_grants()

                require(len(approved) == 69,
                        "Unexpected provisioning manifest")

                require(len(before) == 97,
                        "Unexpected initial privilege count")

                require(not before & approved,
                        "Unexpected existing historical grants")

                log.write("PASS: Database and role guards\n")
                log.write("PASS: Initial 97 grants verified\n")

                for table in {grant[1] for grant in approved}:
                    protected = conn.execute("""
                        SELECT relrowsecurity,
                               pg_get_userbyid(relowner)
                        FROM pg_class
                        WHERE oid=to_regclass(%s)
                    """, (f"public.{table}",)).fetchone()

                    require(
                        protected == (True, MIGRATOR),
                        f"Unsafe table ownership or RLS: {table}",
                    )

                for grant in sorted(approved):
                    kind, table, privilege = grant[:3]

                    if kind == "TABLE":
                        statement = sql.SQL(
                            "GRANT {} ON TABLE {} TO {}"
                        ).format(
                            sql.SQL(privilege),
                            sql.Identifier("public", table),
                            sql.Identifier(RUNTIME),
                        )
                    else:
                        statement = sql.SQL(
                            "GRANT UPDATE ({}) ON TABLE {} TO {}"
                        ).format(
                            sql.Identifier(grant[3]),
                            sql.Identifier("public", table),
                            sql.Identifier(RUNTIME),
                        )

                    conn.execute(statement)
                    log.write("GRANTED: " + " | ".join(grant) + "\n")

                after = privileges(conn)

                require(
                    after == before | approved,
                    "Unexpected effective privilege changes",
                )

                require(len(after) == 166,
                        "Final privilege count mismatch")

                protected = conn.execute("""
                    SELECT
                        has_table_privilege(
                            %s,'public.supplier_code_counters',
                            'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                        ),
                        has_any_column_privilege(
                            %s,'public.supplier_code_counters',
                            'SELECT,INSERT,UPDATE,REFERENCES'
                        ),
                        has_function_privilege(
                            %s,'public.allocate_supplier_code()',
                            'EXECUTE'
                        ),
                        has_table_privilege(
                            %s,'public.suppliers',
                            'DELETE,TRUNCATE,TRIGGER,UPDATE'
                        ),
                        has_column_privilege(
                            %s,'public.suppliers',
                            'supplier_code','UPDATE'
                        )
                """, (RUNTIME,) * 5).fetchone()

                require(
                    protected == (False,) * 5,
                    "Supplier security protection failed",
                )

                conn.commit()

                log.write("\nPASS: Exactly 69 grants restored\n")
                log.write("PASS: Final 166 effective grants\n")
                log.write("PASS: No unexpected privilege changes\n")
                log.write("PASS: Supplier counter protections preserved\n")
                log.write("FINAL RESULT: PASS\n")

                print("PASS: Runtime provisioning completed")

        except Exception as exc:
            failed = True
            log.write(
                safe_error(exc) + "\n"
            )
            log.write("FINAL RESULT: FAIL\n")

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
