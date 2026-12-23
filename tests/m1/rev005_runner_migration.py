"""REV-005 migration verification on disposable CI PostgreSQL."""

import os
import hashlib
from psycopg import sql
from uuid import uuid4

import psycopg

from app.database.m0_runner_guard import (
    require_runner,
    runner_url,
    verify_runner,
)
from tests.foundation import m0_runner_recovery as m0
from tests.m1 import m1_2_runner_enforcement as rls

BASE = "1b2c3d4e5f60"
HEAD = "34e5ab9c7d21"
DATABASE = "m0_upgrade"

REVISIONS = (
    "12b38fec0ced",
    "01c58d37578a",
    "23d49a8b6e10",
    "34e5ab9c7d21",
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_schema(conn):
    tables = dict(
        (name, (enabled, forced))
        for name, enabled, forced in conn.execute("""
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relkind = 'r'
        """).fetchall()
    )

    require(len(tables) == 36, "Unexpected table inventory")

    require(
        all(flags[0] for name, flags in tables.items()
            if name != "alembic_version"),
        "Application table without RLS",
    )

    for table in (
        "suppliers",
        "supplier_code_counters",
        "master_data_requests",
    ):
        require(
            tables.get(table) == (True, True),
            f"Forced RLS missing: {table}",
        )

    require(
        "supplier_categories" in tables,
        "Supplier categories missing",
    )

    require(
        conn.execute("""
            SELECT count(*) FROM pg_constraint
            WHERE connamespace = 'public'::regnamespace
              AND NOT convalidated
        """).fetchone() == (0,),
        "Unvalidated database constraints",
    )

    print("PASS: REV-005 schema and RLS")


def verify_runtime(database=DATABASE):
    url = runner_url(database, "m0_runtime")

    verify_runner(
        url,
        database=database,
        role="m0_runtime",
    )

    with psycopg.connect(url) as conn:
        require(
            conn.execute("""
                SELECT
                    has_database_privilege(
                        current_user,current_database(),'CREATE'
                    ),
                    has_schema_privilege(
                        current_user,'public','CREATE'
                    ),
                    pg_has_role(
                        current_user,'m0_migrator','MEMBER'
                    )
            """).fetchone() == (False, False, False),
            "Unsafe runtime role privileges",
        )

        require(
            conn.execute("""
                SELECT
                    has_table_privilege(
                        current_user,
                        'public.supplier_code_counters',
                        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                    ),
                    has_any_column_privilege(
                        current_user,
                        'public.supplier_code_counters',
                        'SELECT,INSERT,UPDATE,REFERENCES'
                    ),
                    has_function_privilege(
                        current_user,
                        'public.allocate_supplier_code()',
                        'EXECUTE'
                    ),
                    has_table_privilege(
                        current_user,
                        'public.suppliers',
                        'DELETE,TRUNCATE,TRIGGER,UPDATE'
                    ),
                    has_column_privilege(
                        current_user,
                        'public.suppliers',
                        'supplier_code',
                        'UPDATE'
                    )
            """).fetchone() == (False,) * 5,
            "Supplier code protection violated",
        )

        for table in (
            "suppliers",
            "supplier_categories",
            "master_data_requests",
        ):
            require(
                conn.execute("""
                    SELECT
                        has_table_privilege(
                            current_user,%s,'SELECT'
                        ),
                        has_table_privilege(
                            current_user,%s,'DELETE,TRUNCATE'
                        )
                """, (f"public.{table}",) * 2).fetchone()
                == (True, False),
                f"Unsafe runtime access: {table}",
            )

        for table in (
            "suppliers",
            "supplier_categories",
            "master_data_requests",
        ):
            require(
                conn.execute(
                    f"SELECT count(*) FROM public.{table}"
                ).fetchone() == (0,),
                f"Missing tenant context exposed rows: {table}",
            )

        conn.rollback()

    print("PASS: Restricted REV-005 runtime privileges")


def verify_supplier_isolation():
    require_runner()

    migrator = runner_url(DATABASE)
    runtime = runner_url(DATABASE, "m0_runtime")

    verify_runner(migrator, database=DATABASE, role="m0_migrator")
    verify_runner(runtime, database=DATABASE, role="m0_runtime")

    tenants = [
        (uuid4(), uuid4(), uuid4()),
        (uuid4(), uuid4(), uuid4()),
    ]

    with admin_connection(DATABASE) as conn:
        for business, role, actor in tenants:
            conn.execute("""
                INSERT INTO public.businesses
                    (id,name,status,currency)
                VALUES (%s,%s,'active','PKR')
            """, (business, f"Synthetic REV005 {business}"))

            conn.execute("""
                INSERT INTO public.roles
                    (id,business_id,name,is_owner)
                VALUES (%s,%s,'Synthetic Owner',true)
            """, (role, business))

            conn.execute("""
                INSERT INTO public.profiles
                    (id,business_id,role_id,name,status,is_platform_admin)
                VALUES (%s,%s,%s,'Synthetic Actor','active',false)
            """, (actor, business, role))

        conn.commit()

    def bind(conn, tenant):
        conn.execute("""
            SELECT set_config('app.business_id',%s,true),
                   set_config('app.actor_id',%s,true)
        """, (str(tenant[0]), str(tenant[2])))

    def insert_supplier(conn, tenant):
        return conn.execute("""
            INSERT INTO public.suppliers
                (id,business_id,name,status)
            VALUES (%s,%s,%s,'active')
            RETURNING id,supplier_code
        """, (
            uuid4(),
            tenant[0],
            f"Synthetic Supplier {uuid4()}",
        )).fetchone()

    def denied(conn, statement, params=()):
        try:
            with conn.transaction():
                conn.execute(statement, params)
        except psycopg.Error as exc:
            require(
                exc.sqlstate == "42501",
                f"Unexpected denial SQLSTATE: {exc.sqlstate}",
            )
            return

        raise RuntimeError("Prohibited operation succeeded")

    a, b = tenants

    with psycopg.connect(runtime) as conn:
        bind(conn, a)
        first_a = insert_supplier(conn, a)
        require(first_a[1] == "SUP-000001", "Tenant A first code")
        conn.commit()

    with psycopg.connect(runtime) as conn:
        bind(conn, b)
        first_b = insert_supplier(conn, b)
        require(first_b[1] == "SUP-000001", "Tenant B first code")
        conn.commit()

    print("PASS: Independent tenant supplier numbering")

    with psycopg.connect(runtime) as conn:
        bind(conn, a)
        rolled_back = insert_supplier(conn, a)
        require(rolled_back[1] == "SUP-000002", "Rollback code mismatch")
        conn.rollback()

    with psycopg.connect(runtime) as conn:
        bind(conn, a)
        second_a = insert_supplier(conn, a)
        require(second_a[1] == "SUP-000002", "Rollback consumed code")
        conn.commit()

    print("PASS: Transactional supplier allocation")

    with psycopg.connect(runtime) as conn:
        bind(conn, a)

        require(
            conn.execute("""
                SELECT count(*) FROM public.suppliers
                WHERE id=%s
            """, (first_b[0],)).fetchone() == (0,),
            "Cross-tenant supplier read exposed data",
        )

        require(
            conn.execute("""
                UPDATE public.suppliers
                SET name='Prohibited change'
                WHERE id=%s
            """, (first_b[0],)).rowcount == 0,
            "Cross-tenant supplier update succeeded",
        )

        denied(conn, """
            INSERT INTO public.suppliers
                (id,business_id,name,status)
            VALUES (%s,%s,'Prohibited supplier','active')
        """, (uuid4(), b[0]))

        denied(conn, """
            DELETE FROM public.suppliers WHERE id=%s
        """, (first_a[0],))

        denied(conn, """
            UPDATE public.suppliers
            SET supplier_code='SUP-999999'
            WHERE id=%s
        """, (first_a[0],))

        denied(conn, "SELECT * FROM public.supplier_code_counters")

        conn.rollback()

    print("PASS: Cross-tenant and protected supplier operations denied")

    with psycopg.connect(runtime) as conn:
        require(
            conn.execute("""
                SELECT count(*) FROM public.suppliers
                WHERE id IN (%s,%s,%s)
            """, (
                first_a[0], first_b[0], second_a[0],
            )).fetchone() == (0,),
            "Missing tenant context exposed suppliers",
        )

        conn.rollback()

    print("PASS: Missing tenant context with populated fixtures")

    category_a = uuid4()
    category_b = uuid4()
    category_name = f"Synthetic Category {uuid4()}"
    request_key = uuid4()

    for tenant, category in ((a, category_a), (b, category_b)):
        with psycopg.connect(runtime) as conn:
            bind(conn, tenant)

            conn.execute("""
                INSERT INTO public.supplier_categories
                    (id,business_id,name)
                VALUES (%s,%s,%s)
            """, (category, tenant[0], category_name))

            conn.commit()

    print("PASS: Independent tenant category names")

    with psycopg.connect(runtime) as conn:
        bind(conn, a)

        require(
            conn.execute("""
                SELECT count(*) FROM public.supplier_categories
                WHERE id=%s
            """, (category_a,)).fetchone() == (1,),
            "Own category not visible",
        )

        require(
            conn.execute("""
                SELECT count(*) FROM public.supplier_categories
                WHERE id=%s
            """, (category_b,)).fetchone() == (0,),
            "Foreign category visible",
        )

        require(
            conn.execute("""
                UPDATE public.supplier_categories
                SET name='Prohibited change'
                WHERE id=%s
            """, (category_b,)).rowcount == 0,
            "Foreign category update succeeded",
        )

        denied(conn, """
            INSERT INTO public.supplier_categories
                (id,business_id,name)
            VALUES (%s,%s,'Prohibited category')
        """, (uuid4(), b[0]))

        denied(conn, """
            DELETE FROM public.supplier_categories
            WHERE id=%s
        """, (category_a,))

        conn.rollback()

    print("PASS: Supplier category isolation")

    def reserve(conn, tenant):
        return conn.execute("""
            INSERT INTO public.master_data_requests
                (business_id,actor_id,operation,request_key,fingerprint)
            VALUES (%s,%s,'supplier_create',%s,%s)
            ON CONFLICT DO NOTHING
            RETURNING request_key
        """, (
            tenant[0], tenant[2], request_key, "a" * 64,
        )).fetchone()

    with psycopg.connect(runtime) as conn:
        bind(conn, a)

        require(
            reserve(conn, a) == (request_key,),
            "Initial reservation failed",
        )

        require(
            reserve(conn, a) is None,
            "Duplicate reservation succeeded",
        )

        require(
            conn.execute("""
                UPDATE public.master_data_requests
                SET result='{"verified":true}'::jsonb
                WHERE request_key=%s
            """, (request_key,)).rowcount == 1,
            "Reservation completion failed",
        )

        require(
            conn.execute("""
                UPDATE public.master_data_requests
                SET result='{"verified":false}'::jsonb
                WHERE request_key=%s
            """, (request_key,)).rowcount == 0,
            "Completed reservation was modified",
        )

        denied(conn, """
            UPDATE public.master_data_requests
            SET fingerprint=%s
            WHERE request_key=%s
        """, ("b" * 64, request_key))

        denied(conn, """
            DELETE FROM public.master_data_requests
            WHERE request_key=%s
        """, (request_key,))

        conn.commit()

    with psycopg.connect(runtime) as conn:
        bind(conn, b)

        require(
            conn.execute("""
                SELECT count(*) FROM public.master_data_requests
                WHERE request_key=%s
            """, (request_key,)).fetchone() == (0,),
            "Foreign reservation visible",
        )

        denied(conn, """
            INSERT INTO public.master_data_requests
                (business_id,actor_id,operation,request_key,fingerprint)
            VALUES (%s,%s,'supplier_create',%s,%s)
        """, (a[0], a[2], uuid4(), "a" * 64))

        require(
            reserve(conn, b) == (request_key,),
            "Independent tenant reservation failed",
        )

        conn.rollback()

    with psycopg.connect(runtime) as conn:
        bind(conn, a)

        require(
            conn.execute("""
                SELECT result FROM public.master_data_requests
                WHERE request_key=%s
            """, (request_key,)).fetchone()
            == ({"verified": True},),
            "Completed reservation result changed",
        )

        conn.rollback()

    with psycopg.connect(runtime) as conn:
        for table in (
            "supplier_categories",
            "master_data_requests",
        ):
            require(
                conn.execute(
                    f"SELECT count(*) FROM public.{table}"
                ).fetchone() == (0,),
                f"Missing tenant context exposed {table}",
            )

        conn.rollback()

    print("PASS: Master data request isolation")



def admin_snapshot(database, projection=None):
    require_runner()

    require(
        database in {"m0_upgrade", "m0_restore"},
        "Unapproved snapshot database",
    )

    verify_runner(
        runner_url(database),
        database=database,
        role="m0_migrator",
    )

    with admin_connection(database) as conn:
        conn.execute("""
            SET TRANSACTION ISOLATION LEVEL
            REPEATABLE READ READ ONLY
        """)

        require(
            conn.execute("""
                SELECT current_database(), current_user,
                       session_user, inet_server_port(),
                       current_setting('server_version_num')::integer
            """).fetchone()[:4]
            == (database, "postgres", "postgres", 5432),
            "Snapshot identity mismatch",
        )

        require(
            conn.execute("""
                SELECT current_setting('server_version_num')::integer
            """).fetchone()[0] // 10000 == 17,
            "Unexpected PostgreSQL version",
        )

        if projection is None:
            projection = {}

            for table, column in conn.execute("""
                SELECT table_name,column_name
                FROM information_schema.columns
                WHERE table_schema='public'
                AND table_name IN (
                    SELECT relname FROM pg_class
                    WHERE relnamespace='public'::regnamespace
                    AND relkind='r'
                )
                ORDER BY table_name,ordinal_position
            """):
                projection.setdefault(table, []).append(column)

        snapshots = {}

        for table, columns in projection.items():
            query = sql.SQL("""
                SELECT row_to_json(t)::text
                FROM (
                    SELECT {} FROM public.{}
                ) t
                ORDER BY row_to_json(t)::text COLLATE "C"
            """).format(
                sql.SQL(",").join(map(sql.Identifier, columns)),
                sql.Identifier(table),
            )

            digest = hashlib.sha256()
            count = 0

            for (row,) in conn.execute(query):
                value = row.encode("utf-8")
                digest.update(len(value).to_bytes(8, "big"))
                digest.update(value)
                count += 1

            snapshots[table] = (count, digest.hexdigest())

        conn.rollback()

    return projection, snapshots


def normalize_restored_expression(value):
    """Normalize PostgreSQL 17 constant varchar-array casts."""
    import re

    if not isinstance(value, str):
        return value

    literal = r"'[a-z_][a-z_0-9]*'"
    element = literal + r"::character varying"

    pattern = re.compile(
        r"\(ARRAY\[("
        + element
        + r"(?:, " + element + r")*)\]\)::text\[\]"
    )

    def expand(match):
        elements = match.group(1).split(", ")
        return "ARRAY[" + ", ".join(
            "(" + item + ")::text"
            for item in elements
        ) + "]"

    return pattern.sub(expand, value)


def normalize_security_rows(name, rows):
    expression_fields = {
        "constraints": (2,),
        "indexes": (2,),
        "policies": (5, 6),
    }

    fields = expression_fields.get(name, ())
    normalized = []

    for row in rows:
        values = list(row)

        for index in fields:
            values[index] = normalize_restored_expression(
                values[index]
            )

        normalized.append(tuple(values))

    return normalized


def security_snapshot(database):
    verify_runner(
        runner_url(database),
        database=database,
        role="m0_migrator",
    )

    queries = {
        "tables": """
            SELECT relname,pg_get_userbyid(relowner),
                   relrowsecurity,relforcerowsecurity,
                   coalesce((
            SELECT string_agg(entry::text, ',' ORDER BY entry::text)
            FROM unnest(
                coalesce(relacl, acldefault('r', relowner))
            ) AS acl(entry)
        ),'')
            FROM pg_class
            WHERE relnamespace='public'::regnamespace
            AND relkind='r'
            ORDER BY relname
        """,
        "columns": """
            SELECT c.relname,a.attname,
                   format_type(a.atttypid,a.atttypmod),
                   a.attnotnull,
                   coalesce((
            SELECT string_agg(entry::text, ',' ORDER BY entry::text)
            FROM unnest(a.attacl) AS acl(entry)
        ),''),
                   coalesce(pg_get_expr(d.adbin,d.adrelid),'')
            FROM pg_attribute a
            JOIN pg_class c ON c.oid=a.attrelid
            LEFT JOIN pg_attrdef d
              ON d.adrelid=a.attrelid AND d.adnum=a.attnum
            WHERE c.relnamespace='public'::regnamespace
            AND c.relkind='r'
            AND a.attnum>0 AND NOT a.attisdropped
            ORDER BY c.relname,a.attnum
        """,
        "constraints": """
            SELECT conrelid::regclass::text,conname,
                   pg_get_constraintdef(oid),convalidated
            FROM pg_constraint
            WHERE connamespace='public'::regnamespace
            ORDER BY 1,2
        """,
        "indexes": """
            SELECT tablename,indexname,indexdef
            FROM pg_indexes
            WHERE schemaname='public'
            ORDER BY 1,2
        """,
        "policies": """
            SELECT tablename,policyname,permissive,
                   roles,cmd,qual,with_check
            FROM pg_policies
            WHERE schemaname='public'
            ORDER BY 1,2
        """,
        "triggers": """
            SELECT tgrelid::regclass::text,tgname,
                   tgenabled,pg_get_triggerdef(oid)
            FROM pg_trigger
            WHERE NOT tgisinternal
            AND tgrelid IN (
                SELECT oid FROM pg_class
                WHERE relnamespace='public'::regnamespace
            )
            ORDER BY 1,2
        """,
        "functions": """
            SELECT proname,pg_get_function_identity_arguments(oid),
                   pg_get_userbyid(proowner),prosecdef,
                   coalesce((
            SELECT string_agg(entry::text, ',' ORDER BY entry::text)
            FROM unnest(
                coalesce(proacl, acldefault('f', proowner))
            ) AS acl(entry)
        ),''),
                   pg_get_functiondef(oid)
            FROM pg_proc
            WHERE pronamespace='public'::regnamespace
            AND prokind='f'
            ORDER BY 1,2
        """,
    }

    with psycopg.connect(runner_url(database)) as conn:
        conn.execute("""
            SET TRANSACTION ISOLATION LEVEL
            REPEATABLE READ READ ONLY
        """)

        result = {
            name: conn.execute(query).fetchall()
            for name, query in queries.items()
        }

        conn.rollback()

    return result


def verify_backup_restore():
    require_clean_environment()

    container = os.environ["M0_SERVICE_CONTAINER_ID"]

    require(
        m0.revision("m0_upgrade") == HEAD,
        "Backup source revision mismatch",
    )

    require(
        m0.revision("m0_restore") is None,
        "Restore target is not empty",
    )

    with psycopg.connect(runner_url("m0_restore")) as conn:
        require(
            conn.execute("""
                SELECT count(*) FROM pg_class
                WHERE relnamespace='public'::regnamespace
                AND relkind IN ('r','p','S','v','m','f')
            """).fetchone() == (0,),
            "Restore target contains existing objects",
        )

    _, before = admin_snapshot("m0_upgrade")
    security_before = security_snapshot("m0_upgrade")

    with admin_connection("m0_upgrade") as conn:
        conn.rollback()

    with admin_connection("m0_restore") as conn:
        conn.rollback()

    dump = "/tmp/rev005-synthetic.dump"

    m0.run(
        "docker", "exec", container,
        "pg_dump", "-U", "postgres",
        "-d", "m0_upgrade",
        "--format=custom",
        f"--file={dump}",
    )

    checksum_before = m0.run(
        "docker", "exec", container,
        "sha256sum", dump,
    ).split()[0]

    require(len(checksum_before) == 64, "Invalid backup checksum")

    m0.run(
        "docker", "exec", container,
        "pg_restore", "-U", "postgres",
        "-d", "m0_restore",
        "--exit-on-error",
        "--single-transaction",
        dump,
    )

    checksum_after = m0.run(
        "docker", "exec", container,
        "sha256sum", dump,
    ).split()[0]

    require(
        checksum_before == checksum_after,
        "Backup checksum changed",
    )

    require(
        m0.revision("m0_restore") == HEAD,
        "Restored revision mismatch",
    )

    _, after = admin_snapshot("m0_restore")
    security_after = security_snapshot("m0_restore")

    require(before == after, "Restored table data mismatch")

    mismatches = []

    for name in security_before:
        expected = normalize_security_rows(
            name, security_before[name]
        )
        actual = normalize_security_rows(
            name, security_after[name]
        )

        if expected == actual:
            continue

        mismatches.append(name)

        expected_rows = {repr(row) for row in expected}
        actual_rows = {repr(row) for row in actual}

        print(
            f"SECURITY MISMATCH: {name}",
            flush=True,
        )

        for row in sorted(expected_rows - actual_rows):
            print(f"SOURCE ONLY: {row}", flush=True)

        for row in sorted(actual_rows - expected_rows):
            print(f"RESTORED ONLY: {row}", flush=True)

    require(
        not mismatches,
        "Restored security/schema mismatch: "
        + ", ".join(mismatches),
    )

    verify_runtime("m0_restore")

    print(f"PASS: Restored {len(after)} tables")
    print(f"PASS: Backup SHA256 {checksum_after}")
    print("PASS: Restored ownership, ACL, RLS and schema")
    print("PASS: Restricted runtime privileges after restoration")



def require_clean_environment():
    require_runner()

    forbidden = {
        "M0_TEST_MODE",
        "LOCAL_BENCHMARK_MODE",
        "REV005_VERIFY_MODE",
    }

    require(
        not any(os.getenv(key) for key in forbidden),
        "Conflicting database execution mode",
    )

    require(
        not any(
            value for key, value in os.environ.items()
            if key.upper().startswith("PG")
        ),
        "External PostgreSQL environment configuration",
    )


def admin_connection(database):
    require_clean_environment()

    require(
        database in {"m0_upgrade", "m0_restore"},
        "Unapproved administrator database",
    )

    verify_runner(
        runner_url(database),
        database=database,
        role="m0_migrator",
    )

    container = os.environ["M0_SERVICE_CONTAINER_ID"]

    require(
        len(container) >= 12
        and all(c in "0123456789abcdef" for c in container.lower()),
        "Invalid service container identity",
    )

    require(
        m0.run(
            "docker", "inspect", "--format",
            "{{.Config.Image}}", container,
        ).strip() == m0.IMAGE,
        "Unexpected service image",
    )

    require(
        m0.run(
            "docker", "port", container, "5432/tcp",
        ).strip() == "127.0.0.1:55432",
        "Unexpected service port binding",
    )

    conn = psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname=database,
        user="postgres",
        sslmode="disable",
        connect_timeout=8,
    )

    try:
        require(
            conn.execute("""
                SELECT current_database(), current_user,
                       session_user, inet_server_port(),
                       current_setting('server_version_num')::integer / 10000,
                       rolsuper
                FROM pg_roles WHERE rolname=current_user
            """).fetchone()
            == (database, "postgres", "postgres", 5432, 17, True),
            "Administrator identity mismatch",
        )

        require(
            conn.execute("""
                SELECT pg_get_userbyid(datdba)
                FROM pg_database
                WHERE datname=current_database()
            """).fetchone() == ("m0_migrator",),
            "Unexpected database owner",
        )

        conn.rollback()
        return conn

    except Exception:
        conn.close()
        raise


def permission_snapshot(database):
    with admin_connection(database) as conn:
        permissions = set(conn.execute("""
            SELECT id,name FROM public.permissions
        """).fetchall())

        assignments = set(conn.execute("""
            SELECT business_id,role_id,permission_id
            FROM public.role_permissions
        """).fetchall())

        conn.rollback()

    return permissions, assignments


def verify_backfill(database):
    with admin_connection(database) as conn:
        require(
            conn.execute("""
                WITH expected AS (
                    SELECT id,supplier_code,
                        row_number() OVER (
                            PARTITION BY business_id
                            ORDER BY created_at NULLS LAST,id
                        ) AS expected_number
                    FROM public.suppliers
                )
                SELECT count(*) FROM expected
                WHERE supplier_code IS DISTINCT FROM
                    'SUP-' || lpad(
                        expected_number::text,
                        greatest(6,length(expected_number::text)),
                        '0'
                    )
            """).fetchone() == (0,),
            "Existing supplier code backfill mismatch",
        )

        require(
            conn.execute("""
                WITH expected AS (
                    SELECT business_id,count(*) AS total
                    FROM public.suppliers
                    GROUP BY business_id
                )
                SELECT count(*)
                FROM expected e
                FULL JOIN public.supplier_code_counters c
                    USING (business_id)
                WHERE e.total IS DISTINCT FROM c.last_value
            """).fetchone() == (0,),
            "Backfilled supplier counter mismatch",
        )

        conn.rollback()

    print("PASS: Deterministic supplier backfill and counters")


def main():
    require_clean_environment()

    mode = os.getenv("REV005_CI_CASE")
    require(
        mode in {"fresh", "populated"},
        "Explicit REV-005 CI case required",
    )

    populated = mode == "populated"

    rls.build_schema(populated=populated)

    if populated:
        rls.seed(
            populated=True,
            canonical_invoice_numbers=True,
        )

    rls.migrate(BASE, rls.HEAD)

    require(
        m0.revision(DATABASE) == BASE,
        "REV-005 baseline mismatch",
    )

    if populated:
        with admin_connection(DATABASE) as conn:
            supplier_id = rls.fixture_id("supplier", 0)
            business = rls.BUSINESSES[0][0]

            row = conn.execute("""
                UPDATE public.suppliers
                SET status = 'inactive'
                WHERE id = %s
                  AND business_id = %s
                  AND status = 'active'
                RETURNING id
            """, (supplier_id, business)).fetchone()

            require(
                row is not None,
                "Historical supplier fixture missing",
            )

            conn.commit()

        print("PASS: Historical inactive supplier seeded")

    original_columns, original_data = admin_snapshot(DATABASE)
    original_permissions, original_assignments = permission_snapshot(DATABASE)

    require(
        len(original_columns) == 33,
        "Unexpected baseline table inventory",
    )

    preserved_columns = {
        table: columns
        for table, columns in original_columns.items()
        if table not in {
            "alembic_version", "permissions", "role_permissions"
        }
    }

    previous = BASE

    for target in REVISIONS:
        rls.migrate(target, previous)
        previous = target
        print(f"PASS: Migration {target}", flush=True)

    require(
        m0.revision(DATABASE) == HEAD,
        "REV-005 final revision mismatch",
    )

    url = runner_url(DATABASE)

    verify_runner(
        url,
        database=DATABASE,
        role="m0_migrator",
    )

    with psycopg.connect(url) as conn:
        verify_schema(conn)
        conn.rollback()

    _, migrated_data = admin_snapshot(
        DATABASE, preserved_columns
    )

    if populated:
        with admin_connection(DATABASE) as conn:
            row = conn.execute("""
                SELECT status, supplier_code, version
                FROM suppliers
                WHERE id = %s AND business_id = %s
            """, (
                rls.fixture_id("supplier", 0),
                rls.BUSINESSES[0][0],
            )).fetchone()

            require(
                row is not None
                and row[0] == "inactive"
                and bool(row[1])
                and row[2] == 1,
                "Historical inactive supplier not preserved",
            )

            conn.rollback()

        print("PASS: Historical inactive supplier preserved")

    for table in preserved_columns:
        require(
            original_data[table] == migrated_data[table],
            f"Existing data changed: {table}",
        )

    print(
        f"PASS: Original data preserved across "
        f"{len(preserved_columns)} tables"
    )

    permissions, assignments = permission_snapshot(DATABASE)

    require(
        original_permissions <= permissions,
        "Existing permissions changed or disappeared",
    )

    require(
        original_assignments <= assignments,
        "Existing role assignments disappeared",
    )

    print("PASS: Existing permissions and role assignments preserved")

    verify_backfill(DATABASE)
    verify_runtime()
    verify_supplier_isolation()
    verify_backup_restore()

    print(f"PASS: REV-005 {mode} migration and schema")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
