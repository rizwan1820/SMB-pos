"""Explicit owner-run verification; importing performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, safe_error
    import hashlib
    from pathlib import Path

    import psycopg
    from psycopg import sql

    SOURCE = "smb_pos_rev005_fresh"
    TARGET = "smb_pos_rev005_recovery"
    HEAD = "34e5ab9c7d21"
    OWNER = "smb_pos_m0_migrator"

    password = secure_password("Local PostgreSQL administrator password: ")

    report = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-recovery-diagnostics.txt")


    def require(condition, message):
        if not condition:
            raise RuntimeError(message)


    def connect(database):
        require(database in (SOURCE, TARGET), "Unapproved database")

        conn = psycopg.connect(
            host="127.0.0.1",
            port=55433,
            dbname=database,
            user="postgres",
            password=password,
            sslmode="disable",
            connect_timeout=5,
        )

        try:
            conn.execute(
                "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )

            identity = conn.execute("""
                SELECT current_database(), current_user,
                       session_user, host(inet_server_addr()),
                       inet_server_port(),
                       current_setting('server_version_num')::integer,
                       pg_get_userbyid(datdba)
                FROM pg_database
                WHERE datname=current_database()
            """).fetchone()

            require(
                identity[:5] == (
                    database, "postgres", "postgres",
                    "127.0.0.1", 55433
                )
                and identity[5] // 10000 == 17
                and identity[6] == OWNER,
                "Database identity mismatch",
            )

            require(
                conn.execute("""
                    SELECT rolsuper FROM pg_roles
                    WHERE rolname=current_user
                """).fetchone() == (True,),
                "Administrator verification failed",
            )

            require(
                conn.execute("""
                    SELECT version_num FROM public.alembic_version
                """).fetchall() == [(HEAD,)],
                "Unexpected migration revision",
            )

            conn.execute("SET LOCAL statement_timeout='60s'")
            conn.execute("SET LOCAL lock_timeout='5s'")

            return conn

        except Exception:
            conn.close()
            raise


    def tables(conn):
        return conn.execute("""
            SELECT tablename FROM pg_tables
            WHERE schemaname='public'
            ORDER BY tablename
        """).fetchall()


    def digest(conn, table):
        checksum = hashlib.sha256()
        count = 0

        with conn.cursor(name="recovery_rows") as cursor:
            cursor.execute(
                sql.SQL("""
                    SELECT to_jsonb(t)::text
                    FROM {} AS t
                    ORDER BY (to_jsonb(t)::text) COLLATE "C"
                """).format(sql.Identifier("public", table))
            )

            for (row,) in cursor:
                data = row.encode("utf-8")
                checksum.update(len(data).to_bytes(8, "big"))
                checksum.update(data)
                count += 1

        return count, checksum.hexdigest()


    CHECKS = {
        "Table ownership, ACL and RLS": """
            SELECT c.relname, c.relkind,
                   pg_get_userbyid(c.relowner),
                   c.relrowsecurity, c.relforcerowsecurity,
                   ARRAY(
                       SELECT x::text FROM unnest(c.relacl) x
                       ORDER BY x::text
                   )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public'
              AND c.relkind IN ('r','p','S','v','m')
            ORDER BY c.relname
        """,

        "Column definitions and ACL": """
            SELECT c.relname, a.attname,
                   format_type(a.atttypid,a.atttypmod),
                   a.attnotnull, a.attidentity, a.attgenerated,
                   pg_get_expr(d.adbin,d.adrelid),
                   ARRAY(
                       SELECT x::text FROM unnest(a.attacl) x
                       ORDER BY x::text
                   )
            FROM pg_attribute a
            JOIN pg_class c ON c.oid=a.attrelid
            JOIN pg_namespace n ON n.oid=c.relnamespace
            LEFT JOIN pg_attrdef d
              ON d.adrelid=a.attrelid AND d.adnum=a.attnum
            WHERE n.nspname='public'
              AND c.relkind IN ('r','p')
              AND a.attnum>0 AND NOT a.attisdropped
            ORDER BY c.relname,a.attnum
        """,

        "Constraints": """
            SELECT c.relname, x.conname,
                   pg_get_constraintdef(x.oid),
                   x.convalidated
            FROM pg_constraint x
            JOIN pg_class c ON c.oid=x.conrelid
            JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public'
            ORDER BY c.relname,x.conname
        """,

        "Indexes": """
            SELECT tablename,indexname,indexdef
            FROM pg_indexes
            WHERE schemaname='public'
            ORDER BY tablename,indexname
        """,

        "RLS policies": """
            SELECT tablename,policyname,permissive,
                   roles,cmd,qual,with_check
            FROM pg_policies
            WHERE schemaname='public'
            ORDER BY tablename,policyname
        """,

        "Triggers": """
            SELECT c.relname,t.tgname,
                   t.tgenabled,pg_get_triggerdef(t.oid)
            FROM pg_trigger t
            JOIN pg_class c ON c.oid=t.tgrelid
            JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public'
              AND NOT t.tgisinternal
            ORDER BY c.relname,t.tgname
        """,

        "Functions, ownership and security": """
            SELECT p.proname,
                   pg_get_function_identity_arguments(p.oid),
                   pg_get_functiondef(p.oid),
                   pg_get_userbyid(p.proowner),
                   p.prosecdef,p.proconfig,
                   ARRAY(
                       SELECT x::text FROM unnest(p.proacl) x
                       ORDER BY x::text
                   )
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid=p.pronamespace
            WHERE n.nspname='public'
              AND p.prokind IN ('f','p')
            ORDER BY p.proname,
                     pg_get_function_identity_arguments(p.oid)
        """,

        "Runtime security restrictions": """
            SELECT
                has_schema_privilege(
                    'smb_pos_m0_runtime','public','CREATE'
                ),
                has_database_privilege(
                    'smb_pos_m0_runtime',current_database(),'CREATE'
                ),
                has_table_privilege(
                    'smb_pos_m0_runtime',
                    'public.supplier_code_counters',
                    'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES'
                ),
                has_any_column_privilege(
                    'smb_pos_m0_runtime',
                    'public.supplier_code_counters',
                    'SELECT,INSERT,UPDATE,REFERENCES'
                ),
                has_function_privilege(
                    'smb_pos_m0_runtime',
                    'public.allocate_supplier_code()',
                    'EXECUTE'
                ),
                has_table_privilege(
                    'smb_pos_m0_runtime',
                    'public.suppliers',
                    'DELETE,TRUNCATE,UPDATE,TRIGGER'
                ),
                has_column_privilege(
                    'smb_pos_m0_runtime',
                    'public.suppliers','supplier_code','UPDATE'
                )
        """,
    }

    failed = False

    with report.open("x", encoding="utf-8") as log:
        try:
            with connect(SOURCE) as source, connect(TARGET) as target:

                log.write("PASS: Both database identities verified\n")
                log.write("PASS: Both migration revisions verified\n")

                inventory = tables(source)

                require(
                    inventory == tables(target),
                    "Table inventory mismatch",
                )

                require(len(inventory) == 36, "Unexpected table count")

                log.write("PASS: All 36 tables present\n\n")
                log.write("=== EXACT DATA RECONCILIATION ===\n")

                total = 0

                for (table,) in inventory:
                    original = digest(source, table)
                    restored = digest(target, table)

                    require(
                        original == restored,
                        f"Data mismatch: {table}",
                    )

                    total += original[0]

                    log.write(
                        f"PASS: {table} | "
                        f"rows={original[0]} | "
                        f"SHA256={original[1]}\n"
                    )

                log.write(f"\nTotal identical rows: {total}\n")
                log.write("\n=== SCHEMA AND SECURITY ===\n")

                for name, query in CHECKS.items():
                    original = source.execute(query).fetchall()
                    restored = target.execute(query).fetchall()

                    if original != restored:
                        failed = True
                        log.write(f"\nMISMATCH: {name}\n")

                        original_rows = {repr(row) for row in original}
                        restored_rows = {repr(row) for row in restored}

                        for row in sorted(original_rows - restored_rows):
                            log.write(f"SOURCE ONLY: {row}\n")

                        for row in sorted(restored_rows - original_rows):
                            log.write(f"RESTORED ONLY: {row}\n")

                        continue

                    if name == "Runtime security restrictions":
                        require(
                            restored == [(False,) * 7],
                            "Unsafe runtime privileges",
                        )

                    log.write(f"PASS: {name}\n")

                for conn in (source, target):
                    require(
                        conn.execute("""
                            SELECT count(*) FROM public.suppliers
                        """).fetchone()[0] == 6,
                        "Unexpected synthetic supplier count",
                    )

                    require(
                        conn.execute("""
                            SELECT last_value
                            FROM public.supplier_code_counters
                            ORDER BY last_value
                        """).fetchall() == [
                            (1,), (5,), (9223372036854775807,)
                        ],
                        "Supplier counter mismatch",
                    )

                log.write("PASS: Six synthetic suppliers preserved\n")
                log.write("PASS: All three counter values preserved\n")
                log.write("PASS: Exhausted counter preserved\n")

                source.rollback()
                target.rollback()

                log.write("\nFINAL RESULT: " + ("FAIL" if failed else "PASS") + "\n")

        except Exception as exc:
            failed = True
            log.write(
                "\nFAIL: " +
                safe_error(exc) +
                "\nFINAL RESULT: FAIL\n"
            )

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
