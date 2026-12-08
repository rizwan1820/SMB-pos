"""Least-privilege tenant DML grants for reviewed disposable roles only."""

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from migrations.versions.c83d4e5f6071_enforce_tenant_rls import (
    INSERT_ONLY, LOCK_ONLY, MASTER_WRITERS, TENANT_TABLES,
)


EDITABLE = {
    "categories": ("name", "status"),
    "products": ("category_id", "name", "sku", "barcode", "cost_price",
                 "selling_price", "tax_rate", "status", "low_stock_threshold", "updated_at"),
    "suppliers": ("name", "contact_person", "phone", "email", "address",
                  "notes", "status", "updated_at"),
    "customers": ("name", "phone", "email", "address", "customer_type",
                  "notes", "status", "updated_at"),
}


def assert_restricted(cur, runtime_role: str, *, before: bool) -> None:
    all_tables = ("businesses", "profiles", "permissions") + TENANT_TABLES
    allowed_insert = set(MASTER_WRITERS + INSERT_ONLY)
    for table in all_tables:
        relation = f"public.{table}"
        cur.execute("""SELECT has_table_privilege(%s,%s,'INSERT'),
            has_table_privilege(%s,%s,'DELETE'), has_table_privilege(%s,%s,'TRUNCATE')""",
                    (runtime_role, relation, runtime_role, relation, runtime_role, relation))
        insert, delete, truncate = cur.fetchone()
        if insert != (not before and table in allowed_insert) or delete or truncate:
            raise RuntimeError(f"Unexpected runtime table privilege: {table}")
        cur.execute("""SELECT column_name FROM information_schema.columns
            WHERE table_schema='public' AND table_name=%s""", (table,))
        columns = [row[0] for row in cur.fetchall()]
        allowed_update = set() if before else set(EDITABLE.get(table, ()))
        if not before and table in LOCK_ONLY:
            allowed_update.add("id")
        for column in columns:
            cur.execute("SELECT has_column_privilege(%s,%s,%s,'UPDATE')",
                        (runtime_role, relation, column))
            if cur.fetchone() != (column in allowed_update,):
                raise RuntimeError(f"Unexpected runtime update privilege: {table}.{column}")
        if not before:
            cur.execute("SELECT has_table_privilege(%s,%s,'SELECT')", (runtime_role, relation))
            if cur.fetchone() != (True,):
                raise RuntimeError(f"Runtime read grant missing: {table}")


def grant_runtime(conn: psycopg.Connection, runtime_role: str) -> None:
    if runtime_role not in {"smb_pos_m0_runtime", "m0_runtime"}:
        raise RuntimeError("Unexpected runtime grant role")
    expected_migrator = "smb_pos_m0_migrator" if runtime_role.startswith("smb_pos") else "m0_migrator"
    with conn.cursor() as cur:
        cur.execute("SELECT current_user, (SELECT version_num FROM public.alembic_version)")
        if cur.fetchone() != (expected_migrator, "c83d4e5f6071"):
            raise RuntimeError("Runtime grant target identity or revision mismatch")
        assert_restricted(cur, runtime_role, before=True)
        for table in ("businesses", "profiles", "permissions") + TENANT_TABLES:
            cur.execute("SELECT relrowsecurity FROM pg_class WHERE oid=to_regclass(%s)", (f"public.{table}",))
            if cur.fetchone() != (True,):
                raise RuntimeError(f"RLS is not active on {table}")
            cur.execute(sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(
                sql.Identifier("public", table), sql.Identifier(runtime_role)))
        for table in MASTER_WRITERS + INSERT_ONLY:
            cur.execute(sql.SQL("GRANT INSERT ON TABLE {} TO {}").format(
                sql.Identifier("public", table), sql.Identifier(runtime_role)))
        for table, columns in EDITABLE.items():
            cur.execute(sql.SQL("GRANT UPDATE ({}) ON TABLE {} TO {}").format(
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                sql.Identifier("public", table), sql.Identifier(runtime_role)))
        for table in LOCK_ONLY:
            cur.execute(sql.SQL("GRANT UPDATE (id) ON TABLE {} TO {}").format(
                sql.Identifier("public", table), sql.Identifier(runtime_role)))
        assert_restricted(cur, runtime_role, before=False)


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    verify_connection(settings["M0_TEST_RUNTIME_DATABASE_URL"], "smb_pos_m0_runtime")
    url = make_url(raw).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False), sslmode="require", connect_timeout=8) as conn:
        grant_runtime(conn, "smb_pos_m0_runtime")
        conn.commit()
    print("PASS: guarded M1.2 tenant runtime SELECT, insert and column-limited update grants; no role/profile/global security DML")


if __name__ == "__main__":
    main()
