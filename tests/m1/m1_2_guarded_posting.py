"""Rollback-contained checkout, receiving and return under guarded runtime RLS."""

import os
from uuid import UUID, uuid4
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    os.environ["DATABASE_URL"] = raw
    os.environ["SUPABASE_URL"] = PROJECT_URL
    os.environ["SUPABASE_KEY"] = "synthetic-test-only"
    from app.auth.actor import resolve_actor
    from app.database.tenant_context import bind_verified_actor, tenant_session
    from app.models.order_item import OrderItem
    from app.schemas.category import CategoryCreate
    from app.schemas.customer import CustomerCreate
    from app.schemas.inventory import OpeningStockCreate
    from app.schemas.order import CheckoutItem, CheckoutRequest, PaymentMethod
    from app.schemas.product import ProductCreate
    from app.schemas.return_schema import RefundMethod, ReturnItemRequest, ReturnRequest
    from app.schemas.stock_receipt import StockReceiptCreate, StockReceiptItemCreate
    from app.schemas.supplier import SupplierCreate
    from app.services import (
        category_service, customer_service, inventory_service, order_service,
        product_service, return_service, stock_receipt_service, supplier_service,
    )
    from app.services.business_time import business_date
    from app.models.business import Business
    from sqlalchemy import select

    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        actors = []
        for profile_id, _, business_id, _ in ACCOUNTS:
            with Session(engine) as db:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, str(profile_id))
                if actor.business_id != business_id:
                    raise RuntimeError("Synthetic actor mismatch")
                if actor.session_epoch is None:
                    raise RuntimeError("Current session epoch required")
                product_service.authorize_product_mutation(db, actor, "inventory.opening.post")
                product_service.authorize_product_mutation(
                    db, actor, "suppliers.create"
                )
                actors.append(actor)
                db.rollback()
        modules = (category_service, customer_service, inventory_service, order_service,
                   product_service, return_service, stock_receipt_service, supplier_service)
        with engine.connect() as conn:
            outer = conn.begin()
            factory = lambda: Session(bind=conn, join_transaction_mode="create_savepoint")
            bound = lambda actor: tenant_session(actor, factory)
            patches = [patch.object(module, "tenant_session", bound) for module in modules]
            try:
                for item in patches:
                    item.start()
                a, b = actors
                category = category_service.create_category(CategoryCreate(name="M1.2 posting probe"), a)
                supplier = supplier_service.create_supplier(SupplierCreate(
                    name="M1.2 posting probe", contact_person="Synthetic", phone="000",
                    email="synthetic@example.test", address="Synthetic"), a, uuid4())
                customer = customer_service.create_customer(CustomerCreate(name="M1.2 posting probe"), a)
                product = product_service.create_product(ProductCreate(
                    category_id=category.id, name="M1.2 posting probe", sku="M12-PROBE",
                    barcode="M12-PROBE", cost_price=Decimal("1.00"),
                    selling_price=Decimal("2.00"), tax_rate=Decimal("0")), a)
                with bound(a) as db:
                    zone = db.scalar(select(Business.timezone).where(Business.id == a.business_id))
                inventory_service.create_opening_stock(OpeningStockCreate(
                    product_id=product.id, quantity=Decimal("5"),
                    opening_unit_cost=Decimal("1.00"),
                    effective_date=business_date(zone)), a, uuid4())
                request = CheckoutRequest(customer_id=customer.id,
                    items=[CheckoutItem(product_id=product.id, quantity=Decimal("1"))],
                    payment_method=PaymentMethod.cash)
                try:
                    order_service.checkout(request, b, uuid4())
                except HTTPException as exc:
                    if exc.status_code != 404:
                        raise
                else:
                    raise RuntimeError("Sibling actor could post another tenant's product")
                sale = order_service.checkout(request, a, uuid4())
                if Decimal(sale["total_amount"]) != Decimal("2.00"):
                    raise RuntimeError("Checkout total changed")
                sale["order_id"] = UUID(sale["order_id"])
                with tenant_session(a, factory) as db:
                    item = db.query(OrderItem).filter(OrderItem.order_id == sale["order_id"]).one()
                    order_item_id = item.id
                receipt = stock_receipt_service.create_stock_receipt(StockReceiptCreate(
                    supplier_id=supplier.id, receipt_date=date.today(),
                    items=[StockReceiptItemCreate(product_id=product.id,
                                                  quantity=Decimal("2"), unit_cost=Decimal("1.00"))]), a)
                if len(receipt["items"]) != 1:
                    raise RuntimeError("Stock receipt item missing")
                returned = return_service.create_return(ReturnRequest(
                    order_id=sale["order_id"], reason="Synthetic rollback probe", restock=True,
                    items=[ReturnItemRequest(order_item_id=order_item_id, quantity=Decimal("1"))],
                    refund_method=RefundMethod.cash), a)
                if returned["total_refund_amount"] != Decimal("2.00"):
                    raise RuntimeError("Return amount changed")
                sale_id, receipt_id, return_id = sale["order_id"], receipt["id"], returned["id"]
            finally:
                for item in reversed(patches):
                    item.stop()
                outer.rollback()
        with engine.connect() as conn:
            conn.execute(text("SELECT set_config('app.actor_id', :actor, true)"), {"actor": str(actors[0].id)})
            conn.execute(text("SELECT set_config('app.business_id', :business, true)"), {"business": str(actors[0].business_id)})
            for table, row_id in (("orders", sale_id), ("stock_receipts", receipt_id), ("returns", return_id)):
                if conn.execute(text(f"SELECT count(*) FROM public.{table} WHERE id=:id"), {"id": row_id}).scalar_one():
                    raise RuntimeError("Posting probe escaped outer rollback")
            conn.rollback()
        print("PASS: guarded non-owner checkout, receipt and return posting; sibling denial; outer rollback under RLS")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
