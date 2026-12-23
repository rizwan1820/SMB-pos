"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    from pathlib import Path
    from uuid import uuid4
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    import psycopg

    DATABASE = "smb_pos_rev005_fresh"
    HEAD = "34e5ab9c7d21"
    RUNTIME = "smb_pos_m0_runtime"
    MAX_VALUE = 9223372036854775807

    admin_password = secure_password("Local PostgreSQL administrator password: ")
    runtime_password = secure_password("Local runtime password: ")

    report = new_report_path(Path.home() / "Desktop" / "REV-005" / "REV-005-boundary-verification.txt")

    tenants = [(uuid4(), uuid4(), uuid4()) for _ in range(3)]


    def require(condition, message):
        if not condition:
            raise RuntimeError(message)


    def connect(role):
        require(role in ("postgres", RUNTIME), "Invalid role")

        conn = psycopg.connect(
            host="127.0.0.1",
            port=55433,
            dbname=DATABASE,
            user=role,
            password=admin_password if role == "postgres" else runtime_password,
            sslmode="disable",
            connect_timeout=5,
        )

        try:
            identity = conn.execute("""
                SELECT current_database(), current_user,
                       session_user, host(inet_server_addr()),
                       inet_server_port(),
                       current_setting('server_version_num')::integer,
                       rolsuper, rolbypassrls, rolcreatedb,
                       rolcreaterole, rolreplication
                FROM pg_roles WHERE rolname=current_user
            """).fetchone()

            require(
                identity[:5] == (
                    DATABASE, role, role, "127.0.0.1", 55433
                ) and identity[5] // 10000 == 17,
                "Database identity mismatch",
            )

            if role == RUNTIME:
                require(not any(identity[6:]), "Unsafe runtime role")

                require(conn.execute("""
                    SELECT
                        pg_has_role(current_user,'smb_pos_m0_migrator','MEMBER'),
                        has_schema_privilege(current_user,'public','CREATE'),
                        has_database_privilege(current_user,current_database(),'CREATE')
                """).fetchone() == (False, False, False),
                    "Unsafe runtime privileges")

            conn.execute("SET LOCAL lock_timeout='10s'")
            conn.execute("SET LOCAL statement_timeout='20s'")

            return conn

        except Exception:
            conn.close()
            raise


    def bind(conn, tenant):
        business, role, actor = tenant

        conn.execute("""
            SELECT set_config('app.business_id', %s, true),
                   set_config('app.actor_id', %s, true)
        """, (str(business), str(actor)))


    def insert_supplier(conn, tenant, name):
        return conn.execute("""
            INSERT INTO public.suppliers
                (id,business_id,name,status)
            VALUES (%s,%s,%s,'active')
            RETURNING id,supplier_code
        """, (uuid4(), tenant[0], name)).fetchone()


    def denied(conn, statement, params=(), expected="42501"):
        try:
            with conn.transaction():
                conn.execute(statement, params)

        except psycopg.Error as exc:
            require(
                exc.sqlstate == expected,
                f"Expected {expected}, received {exc.sqlstate}",
            )
            return exc.diag.message_primary

        raise RuntimeError("Prohibited operation unexpectedly succeeded")


    def seed():
        with connect("postgres") as conn:
            require(conn.execute("""
                SELECT version_num FROM public.alembic_version
            """).fetchall() == [(HEAD,)], "Unexpected revision")

            for table in (
                "businesses", "profiles", "roles", "suppliers",
                "supplier_code_counters", "master_data_requests"
            ):
                require(
                    conn.execute(
                        f"SELECT count(*) FROM public.{table}"
                    ).fetchone()[0] == 0,
                    f"Database is not empty: {table}",
                )

            for index, (business, role, actor) in enumerate(tenants):
                conn.execute("""
                    INSERT INTO public.businesses (id,name,status)
                    VALUES (%s,%s,'active')
                """, (business, f"Synthetic REV005 Tenant {index+1}"))

                conn.execute("""
                    INSERT INTO public.roles
                        (id,business_id,name,is_owner)
                    VALUES (%s,%s,'Owner',true)
                """, (role, business))

                conn.execute("""
                    INSERT INTO public.profiles
                        (id,business_id,role_id,name,status,is_platform_admin)
                    VALUES (%s,%s,%s,'Synthetic Actor','active',false)
                """, (actor, business, role))

            # Boundary fixture: only the third synthetic tenant.
            # No existing counter is modified and no trigger is disabled.
            conn.execute("""
                INSERT INTO public.supplier_code_counters
                    (business_id,last_value)
                VALUES (%s,%s)
            """, (tenants[2][0], MAX_VALUE))

            conn.commit()


    def concurrent_round(tenant, expected):
        barrier = Barrier(2, timeout=10)

        def worker(index):
            with connect(RUNTIME) as conn:
                bind(conn, tenant)
                barrier.wait()

                supplier_id, code = insert_supplier(
                    conn, tenant, f"Synthetic Concurrent {uuid4()}"
                )

                conn.commit()
                return supplier_id, code

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(worker, range(2)))

        require(
            len({row[0] for row in results}) == 2,
            "Duplicate supplier identities",
        )

        require(
            sorted(row[1] for row in results) == sorted(expected),
            "Unexpected concurrent supplier codes",
        )


    failed = False

    with report.open("x", encoding="utf-8") as log:

        def passed(message):
            log.write("PASS: " + message + "\n")
            log.flush()

        try:
            # Verify runtime credentials before committing fixtures.
            with connect(RUNTIME) as conn:
                conn.rollback()

            seed()
            passed("Three isolated synthetic tenants created")

            a, b, exhausted = tenants

            concurrent_round(a, ["SUP-000001", "SUP-000002"])
            passed("Concurrent first allocations")

            concurrent_round(a, ["SUP-000003", "SUP-000004"])
            passed("Concurrent subsequent allocations")

            with connect(RUNTIME) as conn:
                bind(conn, b)

                _, code = insert_supplier(conn, b, "Synthetic Tenant B")

                require(code == "SUP-000001", "Tenant sequence not isolated")
                conn.commit()

            passed("Independent tenant numbering")

            with connect(RUNTIME) as conn:
                bind(conn, a)

                _, code = insert_supplier(conn, a, "Synthetic Rollback")
                require(code == "SUP-000005", "Unexpected rollback code")
                conn.rollback()

            with connect(RUNTIME) as conn:
                bind(conn, a)

                _, code = insert_supplier(conn, a, "Synthetic After Rollback")
                require(code == "SUP-000005", "Rollback consumed a code")
                conn.commit()

            passed("Rolled-back allocation safely reused")

            with connect(RUNTIME) as conn:
                bind(conn, a)

                require(conn.execute("""
                    SELECT count(*) FROM public.suppliers
                    WHERE business_id=%s
                """, (b[0],)).fetchone()[0] == 0,
                    "Cross-tenant supplier visibility")

                passed("Cross-tenant supplier read denied")

                denied(conn, """
                    INSERT INTO public.suppliers
                        (id,business_id,name,status)
                    VALUES (%s,%s,'Synthetic Foreign','active')
                """, (uuid4(), b[0]))

                passed("Cross-tenant supplier insert denied")

                operations = (
                    ("Counter SELECT", "SELECT * FROM public.supplier_code_counters"),
                    ("Counter INSERT", """
                        INSERT INTO public.supplier_code_counters
                        (business_id,last_value) VALUES (%s,1)
                    """),
                    ("Counter UPDATE", """
                        UPDATE public.supplier_code_counters SET last_value=2
                    """),
                    ("Counter DELETE", "DELETE FROM public.supplier_code_counters"),
                    ("Counter TRUNCATE", "TRUNCATE public.supplier_code_counters"),
                    ("Supplier DELETE", "DELETE FROM public.suppliers"),
                    ("Supplier TRUNCATE", "TRUNCATE public.suppliers"),
                    ("Supplier code UPDATE", """
                        UPDATE public.suppliers SET supplier_code='SUP-999999'
                    """),
                    ("Allocator direct execution", """
                        SELECT public.allocate_supplier_code()
                    """),
                )

                for name, statement in operations:
                    params = (a[0],) if name == "Counter INSERT" else ()
                    denied(conn, statement, params)
                    passed(name + " denied")

                conn.rollback()

            with connect(RUNTIME) as conn:
                denied(conn, """
                    INSERT INTO public.suppliers
                        (id,business_id,name,status)
                    VALUES (%s,%s,'Synthetic Missing Context','active')
                """, (uuid4(), a[0]))

                conn.rollback()

            passed("Missing tenant context denied")

            with connect(RUNTIME) as conn:
                bind(conn, exhausted)

                message = denied(conn, """
                    INSERT INTO public.suppliers
                        (id,business_id,name,status)
                    VALUES (%s,%s,'Synthetic Exhaustion','active')
                """, (uuid4(), exhausted[0]), expected="22003")

                require(
                    message == "Supplier code sequence exhausted",
                    "Unexpected exhaustion error",
                )

                conn.rollback()

            passed("Actual PostgreSQL BIGINT exhaustion verified")

            with connect("postgres") as conn:
                for tenant, expected_count, expected_counter in (
                    (a, 5, 5),
                    (b, 1, 1),
                    (exhausted, 0, MAX_VALUE),
                ):
                    count = conn.execute("""
                        SELECT count(*) FROM public.suppliers
                        WHERE business_id=%s
                    """, (tenant[0],)).fetchone()[0]

                    counter = conn.execute("""
                        SELECT last_value
                        FROM public.supplier_code_counters
                        WHERE business_id=%s
                    """, (tenant[0],)).fetchone()[0]

                    require(count == expected_count, "Supplier count mismatch")
                    require(counter == expected_counter, "Counter mismatch")

                conn.rollback()

            passed("Final supplier counts and counter integrity")
            log.write("\nFINAL RESULT: PASS\n")

        except Exception as exc:
            failed = True
            message = safe_error(exc)

            if isinstance(exc, RuntimeError):
                known_failures = {
                    "Database is not empty: businesses",
                    "Database is not empty: profiles",
                    "Database is not empty: roles",
                    "Database is not empty: suppliers",
                    "Database is not empty: supplier_code_counters",
                    "Database is not empty: master_data_requests",
                    "Unexpected revision",
                    "Database identity mismatch",
                    "Unsafe runtime role",
                    "Unsafe runtime privileges",
                }

                if str(exc) in known_failures:
                    message += ": " + str(exc)

            for secret in (admin_password, runtime_password):
                if secret:
                    message = message.replace(secret, "[REDACTED]")

            log.write("\nFAIL: " + message + "\n")
            log.write("FINAL RESULT: FAIL\n")

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
