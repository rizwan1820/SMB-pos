"""Import-safe shared read-only recovery/schema verification helpers."""

import hashlib

import re


import psycopg

from psycopg import sql

SOURCE = "smb_pos_rev005_fresh"

TARGET = "smb_pos_rev005_recovery"

HEAD = "34e5ab9c7d21"

OWNER = "smb_pos_m0_migrator"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def connect(database, password, target=TARGET):
    require(target in (TARGET, "smb_pos_rev005_upgrade"), "Unapproved recovery target")
    require(database in (SOURCE, target), "Unapproved database")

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
                   SELECT x::text FROM unnest(
                       COALESCE(
                           c.relacl,
                           acldefault(
                               CASE WHEN c.relkind='S'
                                    THEN 's'::"char"
                                    ELSE 'r'::"char"
                               END,
                               c.relowner
                           )
                       )
                   ) x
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

def normalize_expression(value):
    if not isinstance(value, str):
        return value

    pattern = (
        r"\(ARRAY\[("
        r"'[a-z_]+'::character varying"
        r"(?:, '[a-z_]+'::character varying)*"
        r")\]\)::text\[\]"
    )

    def convert(match):
        elements = match.group(1).split(", ")
        return "ARRAY[" + ", ".join(
            f"({element})::text" for element in elements
        ) + "]"

    return re.sub(pattern, convert, value)

def normalize_rows(name, rows):
    if name not in ("Constraints", "Indexes", "RLS policies"):
        return rows

    return [
        tuple(normalize_expression(value) for value in row)
        for row in rows
    ]
