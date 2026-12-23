"""Guarded non-owner RLS acceptance checks on synthetic SMB-POS-TEST rows."""

import psycopg
from sqlalchemy.engine import make_url
from uuid import uuid4

from app.database.m0_test_guard import load_test_settings, verify_connection
from migrations.versions.c83d4e5f6071_enforce_tenant_rls import TENANT_TABLES
from tests.m1.link_test_profiles import ACCOUNTS


def denied(conn, statement, params=(), code="42501"):
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(statement, params)
    except psycopg.Error as exc:
        if exc.sqlstate == code:
            return
        raise RuntimeError(f"Wrong denial SQLSTATE: {exc.sqlstate}") from None
    raise RuntimeError("Expected RLS or grant denial did not occur")


def main() -> None:
    settings = load_test_settings()
    migrator = settings["M0_TEST_DATABASE_URL"]
    runtime = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migrator, "smb_pos_m0_migrator")
    verify_connection(runtime, "smb_pos_m0_runtime")
    migrator_url = make_url(migrator).set(drivername="postgresql").render_as_string(hide_password=False)
    runtime_url = make_url(runtime).set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(migrator_url, sslmode="require", connect_timeout=8) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM public.alembic_version")
            if cur.fetchone() != ("c83d4e5f6071",):
                raise RuntimeError("Unexpected guarded RLS revision")
            cur.execute("""SELECT relname, relrowsecurity, pg_get_userbyid(relowner)
                FROM pg_class WHERE relnamespace='public'::regnamespace AND relname=ANY(%s)""",
                (list(("businesses", "profiles", "permissions") + TENANT_TABLES),))
            rows = cur.fetchall()
            if len(rows) != 20 or any(not rls or owner != "smb_pos_m0_migrator" for _, rls, owner in rows):
                raise RuntimeError("RLS/owner table inventory mismatch")
        conn.rollback()
    with psycopg.connect(runtime_url, sslmode="require", connect_timeout=8, autocommit=True) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                for table in ("businesses", "roles", "profiles", "customers", "role_permissions", "order_items"):
                    cur.execute(f"SELECT count(*) FROM public.{table}")
                    if cur.fetchone() != (0,):
                        raise RuntimeError(f"Missing context exposed {table}")
                denied(conn, "INSERT INTO categories (id,business_id,name,status) VALUES (%s,%s,'Denied','active')",
                       (uuid4(), ACCOUNTS[0][2]))
        for side, (actor, _, business, role) in enumerate(ACCOUNTS):
            other_actor, _, other_business, _ = ACCOUNTS[1-side]
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(actor),))
                    cur.execute("SELECT count(*) FROM profiles WHERE id=%s", (actor,))
                    if cur.fetchone() != (1,):
                        raise RuntimeError("Actor-only self-read failed")
                    cur.execute("SELECT count(*) FROM profiles WHERE id=%s", (other_actor,))
                    if cur.fetchone() != (0,):
                        raise RuntimeError("Actor-only sibling profile exposed")
                    cur.execute("SELECT count(*) FROM businesses")
                    if cur.fetchone() != (0,):
                        raise RuntimeError("Actor-only tenant root exposed")
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    for table in ("businesses", "roles", "profiles", "customers"):
                        cur.execute(f"SELECT count(*) FROM public.{table} WHERE " +
                                    ("id=%s" if table == "businesses" else "business_id=%s"), (business,))
                        expected = 2 if table == "profiles" else 1
                        if cur.fetchone() != (expected,):
                            raise RuntimeError(f"Own tenant read failed: {table}")
                    cur.execute("SELECT count(*) FROM customers WHERE business_id=%s", (other_business,))
                    if cur.fetchone() != (0,):
                        raise RuntimeError("Cross-tenant customer read exposed")
                    cur.execute("UPDATE customers SET name='Forbidden' WHERE business_id=%s", (other_business,))
                    if cur.rowcount:
                        raise RuntimeError("Cross-tenant customer update succeeded")
                    cur.execute("SELECT id FROM businesses WHERE id=%s FOR UPDATE", (business,))
                    if cur.fetchone() != (business,):
                        raise RuntimeError("Tenant row lock failed")
                    denied(conn, "INSERT INTO categories (id,business_id,name,status) VALUES (%s,%s,'Denied','active')",
                           (uuid4(), other_business))
                    denied(conn, "UPDATE businesses SET id=id WHERE id=%s", (business,), "P0001")
                    denied(conn, "INSERT INTO profiles (id,business_id,role_id,name,status) VALUES (%s,%s,%s,'Denied','active')",
                           (uuid4(), business, role))
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT nullif(current_setting('app.business_id',true),'')")
                    if cur.fetchone() != (None,):
                        raise RuntimeError("Tenant context leaked after transaction")
        print("PASS: guarded non-owner RLS missing/actor-only context, A/B reads, wrong-tenant writes, lock-only grants and transaction clearing")


if __name__ == "__main__":
    main()
