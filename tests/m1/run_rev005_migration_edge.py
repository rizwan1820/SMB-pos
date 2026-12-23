"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    import importlib
    from pathlib import Path
    from uuid import uuid4, UUID

    import psycopg
    from psycopg import sql
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    DATABASE = "smb_pos_rev005_migration_edge"
    OWNER = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"

    report = new_report_path(Path.home() / "Desktop" / "REV-005" / "REV-005-final-technical-verification.txt")

    admin_password = secure_password("Local PostgreSQL administrator password: ")
    owner_password = secure_password("Local migrator password: ")


    def require(condition, message):
        if not condition:
            raise RuntimeError(message)


    def admin_connection(database):
        conn = psycopg.connect(
            host="127.0.0.1",
            port=55433,
            dbname=database,
            user="postgres",
            password=admin_password,
            sslmode="disable",
            connect_timeout=5,
        )

        identity = conn.execute("""
            SELECT current_database(), current_user,
                   host(inet_server_addr()), inet_server_port(),
                   current_setting('server_version_num')::integer,
                   rolsuper
            FROM pg_roles WHERE rolname=current_user
        """).fetchone()

        require(
            identity[:4] == (
                database, "postgres", "127.0.0.1", 55433
            ) and identity[4] // 10000 == 17
            and identity[5],
            "Unsafe administrator connection",
        )

        conn.rollback()
        return conn


    def load_migration(revision):
        files = list(
            Path("migrations/versions").glob(revision + "_*.py")
        )

        require(len(files) == 1, f"Migration not unique: {revision}")

        return importlib.import_module(
            "migrations.versions." + files[0].stem
        )


    def run_migration(conn, module):
        context = MigrationContext.configure(conn)

        with Operations.context(context):
            module.upgrade()


    failed = False

    with report.open("x", encoding="utf-8") as log:

        def passed(message):
            log.write("PASS: " + message + "\n")
            log.flush()

        try:
            from alembic.config import Config
            from alembic.script import ScriptDirectory

            config = Config("alembic.ini")
            directory = ScriptDirectory.from_config(config)

            revisions = list(reversed(list(
                directory.iterate_revisions(
                    "01c58d37578a", "base"
                )
            )))

            require(
                revisions[-1].revision == "01c58d37578a",
                "Unexpected migration chain",
            )

            with admin_connection("postgres") as admin:
                admin.autocommit = True

                existing = admin.execute("""
                    SELECT pg_get_userbyid(datdba)
                    FROM pg_database WHERE datname=%s
                """, (DATABASE,)).fetchone()

                if existing is None:
                    admin.execute(
                        sql.SQL(
                            "CREATE DATABASE {} OWNER {} TEMPLATE template0"
                        ).format(
                            sql.Identifier(DATABASE),
                            sql.Identifier(OWNER),
                        )
                    )
                else:
                    require(existing == (OWNER,), "Database owner mismatch")

            with admin_connection(DATABASE) as admin:
                require(
                    admin.execute("""
                        SELECT count(*) FROM pg_class c
                        JOIN pg_namespace n ON n.oid=c.relnamespace
                        WHERE n.nspname='public'
                    """).fetchone()[0] == 0,
                    "Disposable database is not empty",
                )

            passed("Dedicated empty migration database verified")

            engine = create_engine(
                URL.create(
                    "postgresql+psycopg",
                    username=OWNER,
                    password=owner_password,
                    host="127.0.0.1",
                    port=55433,
                    database=DATABASE,
                ),
                connect_args={
                    "sslmode": "disable",
                    "connect_timeout": 5,
                },
            )

            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    identity = conn.exec_driver_sql("""
                        SELECT current_database(), current_user,
                               session_user, host(inet_server_addr()),
                               inet_server_port(),
                               current_setting('server_version_num')::integer,
                               rolsuper,rolbypassrls,rolcreatedb,
                               rolcreaterole,rolreplication
                        FROM pg_roles WHERE rolname=current_user
                    """).one()

                    require(
                        tuple(identity[:5]) == (
                            DATABASE, OWNER, OWNER,
                            "127.0.0.1", 55433
                        )
                        and identity[5] // 10000 == 17
                        and not any(identity[6:]),
                        "Unsafe migrator connection",
                    )

                    conn.exec_driver_sql(
                        "SET LOCAL statement_timeout='120s'"
                    )

                    for revision in revisions:
                        run_migration(conn, revision.module)

                    passed("Actual migration chain executed to pre-code revision")

                    business = uuid4()

                    conn.exec_driver_sql("""
                        INSERT INTO public.businesses
                            (id,name,status)
                        VALUES (%s,%s,'active')
                    """, (business, "Synthetic Backfill Tenant"))

                    actor = uuid4()
                    role = uuid4()

                    conn.exec_driver_sql("""
                        INSERT INTO public.roles
                            (id,name,business_id,is_owner)
                        VALUES (%s,%s,%s,true)
                    """, (role, "Synthetic Owner", business))

                    conn.exec_driver_sql("""
                        INSERT INTO public.profiles
                            (id,name,business_id,role_id,status)
                        VALUES (%s,%s,%s,%s,'active')
                    """, (actor, "Synthetic Actor", business, role))

                    supplier_ids = [
                        UUID(int=1001),
                        UUID(int=1002),
                        UUID(int=1003),
                    ]

                    for supplier_id, status in (
                        (supplier_ids[2], "active"),
                        (supplier_ids[1], "archived"),
                        (supplier_ids[0], "active"),
                    ):
                        conn.exec_driver_sql("""
                            INSERT INTO public.suppliers
                                (id,business_id,name,status,created_at)
                            VALUES (
                                %s,%s,%s,%s,
                                '2026-01-01 00:00:00+00'
                            )
                        """, (
                            supplier_id,
                            business,
                            "Synthetic Supplier",
                            status,
                        ))

                    before = conn.exec_driver_sql("""
                        SELECT id,business_id,name,status,created_at
                        FROM public.suppliers ORDER BY id
                    """).fetchall()

                    migration = load_migration("23d49a8b6e10")

                    # Introduce an unsafe effective privilege through PUBLIC.
                    # All changes remain inside the disposable transaction.
                    savepoint = conn.begin_nested()

                    try:
                        conn.exec_driver_sql("""
                            GRANT TRIGGER ON public.suppliers TO PUBLIC
                        """)

                        require(
                            conn.exec_driver_sql("""
                                SELECT has_table_privilege(
                                    'smb_pos_m0_runtime',
                                    'public.suppliers','TRIGGER'
                                )
                            """).scalar(),
                            "Unsafe test privilege not established",
                        )

                        try:
                            run_migration(conn, migration)

                        except Exception as exc:
                            require(
                                "Runtime privileges incompatible with trigger-only allocation"
                                in str(exc),
                                "Unexpected migration rejection",
                            )

                        else:
                            raise RuntimeError(
                                "Migration accepted unsafe effective privilege"
                            )

                    finally:
                        savepoint.rollback()

                    passed("Migration rejected unsafe effective PUBLIC privilege")

                    run_migration(conn, migration)

                    conn.exec_driver_sql("SET LOCAL row_security=on")

                    conn.exec_driver_sql("""
                        SELECT set_config('app.actor_id',%s,true),
                               set_config('app.business_id',%s,true)
                    """, (str(actor), str(business)))

                    passed("Post-migration tenant context established")

                    after = conn.exec_driver_sql("""
                        SELECT id,business_id,name,status,created_at
                        FROM public.suppliers ORDER BY id
                    """).fetchall()

                    require(before == after, "Supplier records changed")

                    passed("Original supplier identities and fields preserved")

                    codes = conn.exec_driver_sql("""
                        SELECT id,status,supplier_code
                        FROM public.suppliers ORDER BY id
                    """).fetchall()

                    expected = [
                        (supplier_ids[0], "active", "SUP-000001"),
                        (supplier_ids[1], "archived", "SUP-000002"),
                        (supplier_ids[2], "active", "SUP-000003"),
                    ]

                    require(
                        [tuple(row) for row in codes] == expected,
                        "Unexpected deterministic backfill",
                    )

                    passed("Identical timestamps resolved deterministically by UUID")
                    passed("Archived supplier included in numbering")

                    counter = conn.exec_driver_sql("""
                        SELECT last_value
                        FROM public.supplier_code_counters
                        WHERE business_id=%s
                    """, (business,)).scalar_one()

                    require(counter == 3, "Backfill counter mismatch")

                    passed("Backfill counter matches supplier count")

                    security = conn.exec_driver_sql("""
                        SELECT relrowsecurity,relforcerowsecurity
                        FROM pg_class
                        WHERE oid='public.suppliers'::regclass
                    """).one()

                    require(
                        tuple(security) == (True, True),
                        "Supplier RLS protection missing",
                    )

                    passed("Forced supplier RLS remains enabled")

                finally:
                    transaction.rollback()

            engine.dispose()

            with admin_connection(DATABASE) as conn:
                require(
                    conn.execute("""
                        SELECT count(*) FROM pg_tables
                        WHERE schemaname='public'
                    """).fetchone()[0] == 0,
                    "Temporary migration changes remain",
                )

            passed("Temporary migration and fixture changes rolled back")

            log.write("\nFINAL RESULT: PASS\n")

        except Exception as exc:
            failed = True
            message = safe_error(exc)

            for secret in (admin_password, owner_password):
                if secret:
                    message = message.replace(secret, "[REDACTED]")

            log.write("\nFAIL: " + message + "\n")
            log.write("FINAL RESULT: FAIL\n")

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
