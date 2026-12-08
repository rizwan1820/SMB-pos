"""Disposable PostgreSQL 17 RLS, grant, migration and restore rehearsal."""

import os
import subprocess
import sys
from uuid import NAMESPACE_URL, uuid5

import psycopg

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from migrations.versions.c83d4e5f6071_enforce_tenant_rls import INSERT_ONLY, MASTER_WRITERS, TENANT_TABLES
from tests.foundation import m0_runner_recovery as m0
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1 import m1_runner_migration as m1
from tests.m1 import m1_2_runner_expand as expand
from tests.m1.m1_2_runtime_grants import grant_runtime


HEAD = "c83d4e5f6071"
TABLES = ("businesses", "profiles", "permissions") + TENANT_TABLES


def fixture_id(name: str, side: int = 0):
    return uuid5(NAMESPACE_URL, f"smb-pos-m1-2-ci-{side}-{name}")


def migrate(target: str, expected: str | None) -> None:
    if m0.revision("m0_upgrade") != expected:
        raise RunnerGuardError("Enforcement migration pre-revision mismatch")
    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = "m0_upgrade"
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", target],
                            cwd=m0.ROOT, env=env, capture_output=True, timeout=180)
    if result.returncode or m0.revision("m0_upgrade") != target:
        raise RunnerGuardError(f"Enforcement migration failed: {target}")


def build_schema(populated: bool) -> None:
    m0.verify_service()
    m0.provision()
    if populated:
        scripts = m0.ScriptDirectory.from_config(m0.Config(str(m0.ROOT / "alembic.ini")))
        for item in reversed(list(scripts.iterate_revisions(m0.OLDER, "base"))):
            m0.migrate(item.revision, m0.revision("m0_upgrade"))
        m0.seed_older()
        for item in reversed(list(scripts.iterate_revisions(m0.HEAD, m0.OLDER))):
            m0.migrate(item.revision, m0.revision("m0_upgrade"))
        m1.upgrade("m0_upgrade", m0.HEAD)
        expand.upgrade("m0_upgrade", m1.HEAD)
        migrate(HEAD, expand.HEAD)
    else:
        migrate(HEAD, None)
    verify_runner(runner_url("m0_upgrade"), database="m0_upgrade", role="m0_migrator")
    with psycopg.connect(runner_url("m0_upgrade")) as conn:
        grant_runtime(conn, "m0_runtime")
        conn.commit()


def seed(populated: bool, *, canonical_invoice_numbers: bool = False) -> None:
    with psycopg.connect(runner_url("m0_upgrade")) as conn:
        with conn.cursor() as cur:
            if not populated:
                for business, name, role, profile in BUSINESSES:
                    cur.execute("INSERT INTO businesses (id,name,status,currency) VALUES (%s,%s,'active','PKR')", (business, name))
                    cur.execute("INSERT INTO roles (id,name,business_id) VALUES (%s,'Synthetic role',%s)", (role, business))
                    cur.execute("INSERT INTO profiles (id,name,business_id,role_id,status) VALUES (%s,'Synthetic actor',%s,%s,'active')", (profile, business, role))
            permission = fixture_id("permission")
            cur.execute("INSERT INTO permissions (id,name) VALUES (%s,'m1_2.synthetic.read')", (permission,))
            for side, (business, _, role, profile) in enumerate(BUSINESSES):
                key = lambda name: fixture_id(name, side)
                cur.execute("INSERT INTO role_permissions (business_id,role_id,permission_id) VALUES (%s,%s,%s)", (business, role, permission))
                cur.execute("INSERT INTO categories (id,business_id,name,status) VALUES (%s,%s,%s,'active')", (key("category"), business, f"Synthetic category {side}"))
                cur.execute("""INSERT INTO suppliers (id,business_id,name,contact_person,phone,email,address,status)
                    VALUES (%s,%s,%s,'Synthetic','000','synthetic.invalid@example.test','Synthetic','active')""",
                    (key("supplier"), business, f"Synthetic supplier {side}"))
                cur.execute("INSERT INTO customers (id,business_id,name,status) VALUES (%s,%s,%s,'active')", (key("customer"), business, f"Synthetic customer {side}"))
                cur.execute("""INSERT INTO products (id,business_id,category_id,name,sku,barcode,cost_price,selling_price,tax_rate,status,low_stock_threshold)
                    VALUES (%s,%s,%s,%s,%s,%s,1,2,0,'active',0)""",
                    (key("product"), business, key("category"), f"Synthetic product {side}", f"SYN-{side}", f"SYN-B-{side}"))
                cur.execute("INSERT INTO product_suppliers (business_id,product_id,supplier_id) VALUES (%s,%s,%s)", (business, key("product"), key("supplier")))
                cur.execute("""INSERT INTO orders (id,business_id,customer_id,subtotal,discount_amount,tax_amount,total_amount,status,created_by)
                    VALUES (%s,%s,%s,2,0,0,2,'completed',%s)""", (key("order"), business, key("customer"), profile))
                cur.execute("""INSERT INTO order_items (id,business_id,order_id,product_id,quantity,unit_price,discount_amount,tax_amount,line_total)
                    VALUES (%s,%s,%s,%s,1,2,0,0,2)""", (key("order_item"), business, key("order"), key("product")))
                cur.execute("INSERT INTO payments (id,business_id,order_id,method,amount,status) VALUES (%s,%s,%s,'cash',2,'completed')", (key("payment"), business, key("order")))
                number = "INV-000041" if canonical_invoice_numbers else f"SYN-{side}"
                cur.execute("INSERT INTO invoices (id,business_id,order_id,invoice_number) VALUES (%s,%s,%s,%s)", (key("invoice"), business, key("order"), number))
                cur.execute("""INSERT INTO stock_receipts (id,business_id,supplier_id,receipt_date,total_cost,status,created_by)
                    VALUES (%s,%s,%s,CURRENT_DATE,1,'completed',%s)""", (key("receipt"), business, key("supplier"), profile))
                cur.execute("""INSERT INTO stock_receipt_items (id,business_id,stock_receipt_id,product_id,quantity,unit_cost,line_total)
                    VALUES (%s,%s,%s,%s,1,1,1)""", (key("receipt_item"), business, key("receipt"), key("product")))
                cur.execute("""INSERT INTO inventory_movements (id,business_id,product_id,movement_type,quantity,stock_receipt_id,stock_receipt_item_id,created_by)
                    VALUES (%s,%s,%s,'receipt',1,%s,%s,%s)""", (key("movement"), business, key("product"), key("receipt"), key("receipt_item"), profile))
                cur.execute("""INSERT INTO returns (id,business_id,order_id,customer_id,reason,status,restock,total_refund_amount,created_by)
                    VALUES (%s,%s,%s,%s,'Synthetic','completed',false,2,%s)""", (key("return"), business, key("order"), key("customer"), profile))
                cur.execute("""INSERT INTO return_items (id,business_id,return_id,order_item_id,product_id,quantity,unit_price,discount_amount,tax_amount,line_total)
                    VALUES (%s,%s,%s,%s,%s,1,2,0,0,2)""", (key("return_item"), business, key("return"), key("order_item"), key("product")))
                cur.execute("INSERT INTO refunds (id,business_id,return_id,order_id,method,amount,status) VALUES (%s,%s,%s,%s,'cash',2,'completed')",
                            (key("refund"), business, key("return"), key("order")))
        conn.commit()


def expect_denied(conn, statement: str, params: tuple, code: str = "42501") -> None:
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(statement, params)
    except psycopg.Error as exc:
        if exc.sqlstate == code:
            return
        raise RunnerGuardError(f"Wrong denial SQLSTATE: {exc.sqlstate}") from None
    raise RunnerGuardError("Expected runtime denial did not occur")


def runtime_checks(database: str) -> None:
    verify_runner(runner_url(database, "m0_runtime"), database=database, role="m0_runtime")
    with psycopg.connect(runner_url(database, "m0_runtime"), autocommit=True) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                for table in TABLES:
                    cur.execute(f"SELECT count(*) FROM public.{table}")
                    if cur.fetchone() != (0,):
                        raise RunnerGuardError(f"Missing context exposed {table}")
                expect_denied(conn, "INSERT INTO categories (id,business_id,name) VALUES (%s,%s,'Denied')",
                              (fixture_id("missing-context"), BUSINESSES[0][0]))
        for side, (business, _, role, profile) in enumerate(BUSINESSES):
            other = BUSINESSES[1-side][0]
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT count(*) FROM profiles WHERE id=%s", (profile,))
                    if cur.fetchone() != (1,):
                        raise RunnerGuardError("Actor-only bootstrap self-read failed")
                    cur.execute("SELECT count(*) FROM profiles")
                    if cur.fetchone() != (1,):
                        raise RunnerGuardError("Actor-only bootstrap exposed other profiles")
                    cur.execute("SELECT count(*) FROM profiles WHERE id=%s", (BUSINESSES[1-side][3],))
                    if cur.fetchone() != (0,):
                        raise RunnerGuardError("Actor-only bootstrap exposed sibling tenant profile")
                    cur.execute("SELECT count(*) FROM businesses")
                    if cur.fetchone() != (0,):
                        raise RunnerGuardError("Actor-only context exposed tenant root")
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    for table in TABLES:
                        cur.execute(f"SELECT count(*) FROM public.{table}")
                        if cur.fetchone() != (1,):
                            raise RunnerGuardError(f"Own tenant read failed: {table}")
                    for table in TABLES:
                        if table in {"businesses", "permissions"}:
                            continue
                        cur.execute(f"SELECT count(*) FROM public.{table} WHERE business_id=%s", (other,))
                        if cur.fetchone() != (0,):
                            raise RunnerGuardError(f"Cross-tenant read exposed {table}")
                    cur.execute("UPDATE categories SET name='Forbidden cross-tenant update' WHERE id=%s",
                                (fixture_id("category", 1-side),))
                    if cur.rowcount != 0:
                        raise RunnerGuardError("Cross-tenant update changed another category")
                    cur.execute("SELECT name FROM categories WHERE id=%s", (fixture_id("category", side),))
                    if cur.fetchone() != (f"Synthetic category {side}",):
                        raise RunnerGuardError("Own category was unexpectedly changed")
                    cur.execute("SELECT id FROM businesses WHERE id=%s FOR UPDATE", (business,))
                    if cur.fetchone() != (business,):
                        raise RunnerGuardError("Checkout business row lock failed")
                    cur.execute("SELECT id FROM orders WHERE id=%s FOR UPDATE", (fixture_id("order", side),))
                    if cur.fetchone() is None:
                        raise RunnerGuardError("Return order row lock failed")
                    cur.execute("SELECT id FROM order_items WHERE id=%s FOR UPDATE", (fixture_id("order_item", side),))
                    if cur.fetchone() is None:
                        raise RunnerGuardError("Return item row lock failed")
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT nullif(current_setting('app.business_id',true),'')")
                    if cur.fetchone() != (None,):
                        raise RunnerGuardError("Tenant context leaked after transaction")
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    cur.execute("INSERT INTO categories (id,business_id,name,status) VALUES (%s,%s,'Runtime own','active')",
                                (fixture_id("own_write", side), business))
                    cur.execute("UPDATE categories SET name='Runtime updated' WHERE id=%s", (fixture_id("own_write", side),))
                    if cur.rowcount != 1:
                        raise RunnerGuardError("Own tenant update failed")
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    cur.execute("SELECT name FROM categories WHERE id=%s", (fixture_id("own_write", side),))
                    if cur.fetchone() != ("Runtime updated",):
                        raise RunnerGuardError("Committed own-tenant update was not readable")
            # A new transaction on the same connection must have no context.
            for table in MASTER_WRITERS + INSERT_ONLY:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                        cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                        expect_denied(conn, f"INSERT INTO public.{table} (business_id) VALUES (%s)", (other,))
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    expect_denied(conn, """INSERT INTO products
                        (id,business_id,category_id,name,sku,barcode,cost_price,selling_price,tax_rate,status,low_stock_threshold)
                        VALUES (%s,%s,%s,'Wrong parent','X','X',1,2,0,'active',0)""",
                        (fixture_id("wrong_product", side), business, fixture_id("category", 1-side)), "23503")
                    expect_denied(conn, """INSERT INTO order_items
                        (id,business_id,order_id,product_id,quantity,unit_price,discount_amount,tax_amount,line_total)
                        VALUES (%s,%s,%s,%s,1,2,0,0,2)""",
                        (fixture_id("wrong_item", side), business, fixture_id("order", side), fixture_id("product", 1-side)), "23503")
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    expect_denied(conn, "UPDATE businesses SET id=id WHERE id=%s", (business,), "P0001")
                    expect_denied(conn, "INSERT INTO profiles (id,business_id,role_id,name) VALUES (%s,%s,%s,'Denied')",
                                  (fixture_id("profile_denied", side), business, role))
                    expect_denied(conn, "DELETE FROM categories WHERE id=%s", (fixture_id("category", side),))
        print(f"PASS {database}: non-owner missing/actor-only context, 20 table A/B reads, committed tenant writes, locks, denials and transaction reuse", flush=True)
    # Remove only deterministic synthetic rows so the restored fixture remains
    # identical to the first run; runtime role itself has no DELETE privilege.
    with psycopg.connect(runner_url(database)) as migrator:
        with migrator.cursor() as cur:
            cur.execute("DELETE FROM categories WHERE id IN (%s,%s)",
                        (fixture_id("own_write", 0), fixture_id("own_write", 1)))
            if cur.rowcount != 2:
                raise RunnerGuardError("Synthetic write cleanup mismatch")
        migrator.commit()


def restore_and_check() -> None:
    container = os.environ["M0_SERVICE_CONTAINER_ID"]
    if m0.revision("m0_restore") is not None:
        raise RunnerGuardError("Enforcement restore target is not empty")
    m0.run("docker", "exec", container, "pg_dump", "-U", "m0_migrator", "-d", "m0_upgrade",
           "--format=custom", "--no-owner", "--no-acl", "--file=/tmp/m1-2-rls.dump")
    listing = m0.run("docker", "exec", container, "pg_restore", "--list", "/tmp/m1-2-rls.dump")
    if "TABLE DATA public businesses" not in listing:
        raise RunnerGuardError("RLS archive missing tenant fixture")
    m0.run("docker", "exec", container, "pg_restore", "-U", "m0_migrator", "-d", "m0_restore",
           "--exit-on-error", "--no-owner", "--no-acl", "/tmp/m1-2-rls.dump")
    if m0.revision("m0_restore") != HEAD:
        raise RunnerGuardError("RLS restore revision mismatch")
    with psycopg.connect(runner_url("m0_restore")) as conn:
        grant_runtime(conn, "m0_runtime")
        conn.commit()
    runtime_checks("m0_restore")


def main() -> None:
    populated = os.getenv("M1_2_POPULATED") == "1"
    build_schema(populated)
    seed(populated)
    runtime_checks("m0_upgrade")
    if populated:
        restore_and_check()
    print(f"PASS M1.2 enforcement: {'populated upgrade and restore' if populated else 'fresh install'}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except RunnerGuardError as exc:
        print(f"FAIL M1.2 enforcement: {exc}", flush=True)
        raise SystemExit(1)
