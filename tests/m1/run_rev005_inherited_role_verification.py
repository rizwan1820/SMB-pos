"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    from pathlib import Path
    from uuid import uuid4

    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    from sqlalchemy.exc import DBAPIError
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    DATABASE = "smb_pos_rev005_migration_edge"
    OWNER = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"
    ROLE = "rev005_test_" + uuid4().hex[:12]

    report = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-inherited-role-verification.txt")

    password = secure_password("Local PostgreSQL administrator password: ")


    def require(condition, message):
        if not condition:
            raise RuntimeError(message)


    def migrate(conn, module):
        with Operations.context(MigrationContext.configure(conn)):
            module.upgrade()


    engine = create_engine(
        URL.create(
            "postgresql+psycopg",
            username="postgres",
            password=password,
            host="127.0.0.1",
            port=55433,
            database=DATABASE,
        ),
        connect_args={
            "sslmode": "disable",
            "connect_timeout": 5,
        },
    )

    failed = False

    with report.open("x", encoding="utf-8") as log:

        def passed(message):
            log.write("PASS: " + message + "\n")
            log.flush()

        try:
            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    identity = conn.exec_driver_sql("""
                        SELECT current_database(),current_user,
                               session_user,host(inet_server_addr()),
                               inet_server_port(),
                               current_setting('server_version_num')::integer,
                               rolsuper,
                               pg_get_userbyid(datdba)
                        FROM pg_roles,pg_database
                        WHERE rolname=current_user
                        AND datname=current_database()
                    """).one()

                    require(
                        tuple(identity[:5]) == (
                            DATABASE, "postgres", "postgres",
                            "127.0.0.1", 55433
                        )
                        and identity[5] // 10000 == 17
                        and identity[6]
                        and identity[7] == OWNER,
                        "Unsafe database connection",
                    )

                    require(
                        conn.exec_driver_sql("""
                            SELECT count(*)
                            FROM pg_class c
                            JOIN pg_namespace n
                              ON n.oid=c.relnamespace
                            WHERE n.nspname='public'
                        """).scalar_one() == 0,
                        "Disposable database is not empty",
                    )

                    conn.exec_driver_sql(
                        "SET LOCAL statement_timeout='120s'"
                    )
                    conn.exec_driver_sql(
                        "SET LOCAL lock_timeout='5s'"
                    )

                    passed("Dedicated empty local database verified")

                    roles = conn.exec_driver_sql("""
                        SELECT rolname,rolsuper,rolbypassrls,
                               rolcreatedb,rolcreaterole,rolreplication
                        FROM pg_roles
                        WHERE rolname IN (
                            'smb_pos_m0_migrator',
                            'smb_pos_m0_runtime'
                        )
                    """).fetchall()

                    require(
                        len(roles) == 2
                        and all(not any(row[1:]) for row in roles),
                        "Unsafe baseline role attributes",
                    )

                    require(
                        not conn.exec_driver_sql("""
                            SELECT pg_has_role(
                                'smb_pos_m0_runtime',
                                'smb_pos_m0_migrator',
                                'MEMBER'
                            )
                        """).scalar_one(),
                        "Unexpected existing migrator membership",
                    )

                    passed("Restricted role baseline verified")

                    directory = ScriptDirectory.from_config(
                        Config("alembic.ini")
                    )

                    revisions = list(reversed(list(
                        directory.iterate_revisions(
                            "01c58d37578a", "base"
                        )
                    )))

                    conn.exec_driver_sql(
                        f"SET LOCAL ROLE {OWNER}"
                    )

                    for revision in revisions:
                        migrate(conn, revision.module)

                    passed("Actual pre-code migration chain executed")

                    module = directory.get_revision(
                        "23d49a8b6e10"
                    ).module

                    def expect_rejection(message):
                        try:
                            migrate(conn, module)
                        except DBAPIError as exc:
                            actual = getattr(
                                exc.orig.diag,
                                "message_primary",
                                None,
                            )
                            require(
                                actual == message,
                                "Unexpected migration rejection: "
                                + str(actual),
                            )
                        else:
                            raise RuntimeError(
                                "Unsafe migration was accepted"
                            )

                    # Case 1: inherited migrator membership.
                    savepoint = conn.begin_nested()

                    try:
                        conn.exec_driver_sql("RESET ROLE")

                        conn.exec_driver_sql(
                            f"GRANT {OWNER} TO {RUNTIME} "
                            "WITH INHERIT TRUE"
                        )

                        require(
                            conn.exec_driver_sql(f"""
                                SELECT pg_has_role(
                                    '{RUNTIME}','{OWNER}','MEMBER'
                                )
                            """).scalar_one(),
                            "Test membership not established",
                        )

                        conn.exec_driver_sql(
                            f"SET LOCAL ROLE {OWNER}"
                        )

                        expect_rejection(
                            "Runtime privileges incompatible "
                            "with trigger-only allocation"
                        )

                    finally:
                        savepoint.rollback()

                    passed("Migration rejected inherited migrator membership")

                    require(
                        not conn.exec_driver_sql(f"""
                            SELECT pg_has_role(
                                '{RUNTIME}','{OWNER}','MEMBER'
                            )
                        """).scalar_one(),
                        "Temporary membership remains",
                    )

                    passed("Temporary migrator membership rolled back")

                    # Case 2: inherited default counter privileges.
                    savepoint = conn.begin_nested()

                    try:
                        conn.exec_driver_sql("RESET ROLE")

                        conn.exec_driver_sql(
                            f"CREATE ROLE {ROLE} NOLOGIN "
                            "NOSUPERUSER NOBYPASSRLS "
                            "NOCREATEDB NOCREATEROLE NOREPLICATION"
                        )

                        conn.exec_driver_sql(
                            f"GRANT {ROLE} TO {RUNTIME} "
                            "WITH INHERIT TRUE"
                        )

                        require(
                            conn.exec_driver_sql(f"""
                                SELECT pg_has_role(
                                    '{RUNTIME}','{ROLE}','USAGE'
                                )
                            """).scalar_one(),
                            "Inherited role privileges not established",
                        )

                        conn.exec_driver_sql(
                            f"SET LOCAL ROLE {OWNER}"
                        )

                        conn.exec_driver_sql(f"""
                            ALTER DEFAULT PRIVILEGES
                            FOR ROLE {OWNER}
                            IN SCHEMA public
                            GRANT SELECT ON TABLES TO {ROLE}
                        """)

                        expect_rejection(
                            "Direct supplier counter capability "
                            "remains after revocation"
                        )

                    finally:
                        savepoint.rollback()

                    passed("Migration rejected inherited counter access")

                    require(
                        not conn.exec_driver_sql("""
                            SELECT EXISTS (
                                SELECT 1 FROM pg_roles
                                WHERE rolname=%s
                            )
                        """, (ROLE,)).scalar_one(),
                        "Temporary role remains",
                    )

                    passed("Temporary role and default grants rolled back")

                    # Verify normal migration still succeeds.
                    conn.exec_driver_sql(
                        f"SET LOCAL ROLE {OWNER}"
                    )

                    migrate(conn, module)

                    require(
                        not conn.exec_driver_sql(f"""
                            SELECT has_table_privilege(
                                '{RUNTIME}',
                                'public.supplier_code_counters',
                                'SELECT,INSERT,UPDATE,DELETE,TRUNCATE'
                            )
                            OR has_any_column_privilege(
                                '{RUNTIME}',
                                'public.supplier_code_counters',
                                'SELECT,INSERT,UPDATE,REFERENCES'
                            )
                            OR has_function_privilege(
                                '{RUNTIME}',
                                'public.allocate_supplier_code()',
                                'EXECUTE'
                            )
                        """).scalar_one(),
                        "Unsafe counter capability remains",
                    )

                    passed("Normal migration succeeds with restricted privileges")

                finally:
                    transaction.rollback()

            with engine.connect() as conn:
                require(
                    conn.exec_driver_sql("""
                        SELECT count(*)
                        FROM pg_class c
                        JOIN pg_namespace n
                          ON n.oid=c.relnamespace
                        WHERE n.nspname='public'
                    """).scalar_one() == 0,
                    "Temporary database objects remain",
                )

                require(
                    not conn.exec_driver_sql("""
                        SELECT EXISTS (
                            SELECT 1 FROM pg_roles
                            WHERE rolname=%s
                        )
                    """, (ROLE,)).scalar_one(),
                    "Temporary role remains after rollback",
                )

                require(
                    not conn.exec_driver_sql(f"""
                        SELECT pg_has_role(
                            '{RUNTIME}','{OWNER}','MEMBER'
                        )
                    """).scalar_one(),
                    "Unsafe membership remains after rollback",
                )

            passed("Complete transaction rollback verified")
            log.write("\nFINAL RESULT: PASS\n")

        except Exception as exc:
            failed = True
            message = safe_error(exc)

            if password:
                message = message.replace(password, "[REDACTED]")

            log.write("\nFAIL: " + message + "\n")
            log.write("FINAL RESULT: FAIL\n")

        finally:
            engine.dispose()

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
