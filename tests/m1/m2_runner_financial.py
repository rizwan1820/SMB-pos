"""Exercise real posting only on the isolated, pre-migrated disposable PostgreSQL runner."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
import os
from threading import Barrier
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid4, uuid5
import psycopg
from fastapi import HTTPException
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1.m1_2_runner_enforcement import fixture_id


def race(*actions):
    barrier = Barrier(len(actions))
    def run(action):
        barrier.wait(timeout=10)
        try:
            return action()
        except HTTPException as error:
            return error.status_code
    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        futures = [pool.submit(run, action) for action in actions]
        return [future.result(timeout=45) for future in futures]


def main():
    url = runner_url("m0_upgrade", "m0_runtime")
    verify_runner(url, database="m0_upgrade", role="m0_runtime")
    audit_url = runner_url("m0_upgrade", "m0_migrator")
    verify_runner(audit_url, database="m0_upgrade", role="m0_migrator")
    os.environ.update(DATABASE_URL=url, SUPABASE_URL="https://synthetic.invalid",
                      SUPABASE_KEY="synthetic-test-only")
    from app.auth.actor import Actor
    from app.database.tenant_context import tenant_session
    from app.models.inventory_movement import InventoryMovement
    from app.models.product import Product
    from app.schemas.inventory import StockAdjustmentCreate
    from app.schemas.order import CheckoutRequest
    from app.services import inventory_service, order_service, posting

    engine = create_engine(make_url(url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "disable", "options": "-c statement_timeout=15000"})
    factory = sessionmaker(bind=engine, autoflush=False)
    scoped = lambda actor: tenant_session(actor, factory)
    business, _, _, profile = BUSINESSES[0]
    actor = Actor(profile, "Synthetic Owner", business, uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business}"),
                  "active", False, datetime.now(timezone.utc))
    def new_product(stock):
        product = uuid4()
        with scoped(actor) as db:
            db.add(Product(id=product, business_id=business, category_id=fixture_id("category"),
                           name="Synthetic stock race", sku=str(product), barcode=str(product),
                           cost_price=1, selling_price=2, tax_rate=0))
            db.flush()
            db.add(InventoryMovement(business_id=business, product_id=product, created_by=profile,
                                     quantity=stock, movement_type="opening",
                                     opening_unit_cost=Decimal("1.00"),
                                     effective_date=datetime.now(ZoneInfo("Asia/Karachi")).date()))
            db.commit()
        return product

    def payload(*products):
        return CheckoutRequest(items=[{"product_id": product, "quantity": 1} for product in products],
                               payment_method="cash")

    def snapshot():
        # Runtime RLS filters financial reads to the bound tenant.
        with scoped(actor) as db:
            tables = (
                "orders", "order_items", "payments", "invoices",
                "inventory_movements", "posting_requests"
            )
            counts = tuple(
                db.scalar(text("SELECT count(*) FROM " + table))
                for table in tables
            )
            counter = db.scalar(
                text("SELECT coalesce(sum(last_value),0) FROM invoice_counters")
            )

        # Audit reads require the guarded disposable migrator role.
        with psycopg.connect(audit_url, connect_timeout=8, sslmode="disable") as conn:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY")
                cur.execute(
                    "SELECT set_config('app.actor_id', %s, true), "
                    "set_config('app.business_id', %s, true)",
                    (str(profile), str(business))
                )
                cur.execute(
                    "SELECT count(*) FROM public.admin_audit_events "
                    "WHERE business_id = %s",
                    (business,)
                )
                audit_count = cur.fetchone()[0]

        return (*counts, counter, audit_count)

    try:
        with patch.object(order_service, "tenant_session", scoped), patch.object(inventory_service, "tenant_session", scoped), patch.object(posting, "tenant_session", scoped):
            first, second = new_product(10), new_product(10)
            sale = payload(first, second)
            key = uuid4()
            before = snapshot()
            submit = lambda: order_service.checkout(sale, actor, key)
            result, duplicate = race(submit, submit)
            if not isinstance(result, dict) or result != duplicate or result != posting.checkout_status(actor, key):
                raise RunnerGuardError("Concurrent or recovered checkout did not replay the committed receipt")
            if Decimal(str(result["total_amount"])) != Decimal("4.00"):
                raise RunnerGuardError("Checkout lost exact totals")
            delta = tuple(new - old for new, old in zip(snapshot(), before))
            if delta != (1, 2, 1, 1, 2, 1, 1, 1):
                raise RunnerGuardError("Duplicate posting or counter allocation")
            try:
                order_service.checkout(payload(first), actor, key)
            except HTTPException as exc:
                if exc.status_code != 409:
                    raise
            else:
                raise RunnerGuardError("Changed checkout payload accepted")
            results = race(lambda: order_service.checkout(sale, actor, uuid4()),
                           lambda: order_service.checkout(payload(second, first), actor, uuid4()))
            if len({r["invoice_number"] for r in results}) != 2:
                raise RunnerGuardError("Concurrent reversed baskets collided")

            last_unit = new_product(1)
            adjustment = StockAdjustmentCreate(product_id=last_unit, adjustment_type="adjustment_out", quantity=1)
            def adjust():
                inventory_service.adjust_stock(adjustment, actor)
                return "adjusted"
            outcomes = race(lambda: order_service.checkout(payload(last_unit), actor, uuid4()), adjust)
            if outcomes.count(400) != 1:
                raise RunnerGuardError("Contending stock decrease must reject exactly one writer")
            with scoped(actor) as db:
                balance = db.scalar(text("SELECT sum(quantity) FROM inventory_movements WHERE product_id=:product"),
                                    {"product": last_unit})
                if balance != 0:
                    raise RunnerGuardError("Stock did not reconcile")

            class InjectedFailure(Exception):
                pass
            stages = ("posting_requests", "orders", "invoice_counters", "order_items", "payments",
                      "invoices", "inventory_movements", "admin_audit_events")
            for stage in stages:
                checkpoint = snapshot()
                def fail(conn, cursor, statement, parameters, context, many):
                    first_line = " ".join(statement.lower().split()).replace("public.", "")
                    if first_line.startswith(f"insert into {stage} ") or first_line.startswith(f"insert into {stage}("):
                        raise InjectedFailure(stage)
                event.listen(engine, "after_cursor_execute", fail)
                try:
                    order_service.checkout(sale, actor, uuid4())
                except InjectedFailure:
                    pass
                else:
                    raise RunnerGuardError(f"Missing {stage} rollback injection")
                finally:
                    event.remove(engine, "after_cursor_execute", fail)
                if snapshot() != checkpoint:
                    raise RunnerGuardError(f"Partial posting after {stage}")
    finally:
        engine.dispose()
    print("PASS: runtime replay, conflict, recovery, numbering, stock contention, posting stage rollback")


if __name__ == "__main__":
    main()
