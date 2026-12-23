"""Bounded, tenant-filtered history reads on synthetic in-memory SQLite."""
from tests.m1.sqlite_supplier_codes import install_supplier_codes
from collections import Counter
from datetime import datetime, timezone
from importlib import import_module
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from app.models.customer import Customer
from app.models.inventory_movement import InventoryMovement
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.payment import Payment
from app.models.product import Product
from app.models.refund import Refund
from app.models.stock_receipt import StockReceipt
from app.models.supplier import Supplier
from app.services import customer_service, inventory_service, order_service, return_service, stock_receipt_service, report_service

Return = import_module("app.models.return").Return


class HistoryPaginationTests(TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        self.addCleanup(install_supplier_codes(self.engine))
        self.addCleanup(self.engine.dispose)
        for model in (Customer, InventoryMovement, Invoice, Order, Payment, Product, Refund, StockReceipt, Supplier, Return):
            model.__table__.create(self.engine)
        self.a, self.b, self.customer, self.product = uuid4(), uuid4(), uuid4(), uuid4()
        now = datetime(2026, 12, 15, tzinfo=timezone.utc)
        with Session(self.engine) as db:
            db.add(Customer(id=self.customer, business_id=self.a, name="Synthetic"))
            for tenant, size in ((self.a, 51), (self.b, 3)):
                supplier = uuid4()
                db.add(Supplier(id=supplier, business_id=tenant, name="Synthetic", contact_person="", phone="", email="", address=""))
                for i in range(size):
                    key = self.product if tenant == self.a and i == 0 else uuid4()
                    db.add(Product(id=key, business_id=tenant, category_id=uuid4(), name="Same", sku=f"sku-{i:03}", barcode=str(key), cost_price=2, selling_price=3, tax_rate=0, low_stock_threshold=2))
                    db.add(InventoryMovement(business_id=tenant, product_id=self.product if tenant == self.a else key, movement_type=("opening" if tenant != self.a or i == 0 else "received"), quantity=1, reference=f"ref-{i:03}", created_by=uuid4(), created_at=now))
                    order = uuid4()
                    db.add(Order(id=order, business_id=tenant, customer_id=self.customer if tenant == self.a else None, subtotal=3, total_amount=3, created_by=uuid4(), created_at=now))
                    db.add(Return(business_id=tenant, order_id=order, reason=f"reason-{i:03}", restock=False, total_refund_amount=1, created_by=uuid4(), created_at=now))
                    db.add(StockReceipt(business_id=tenant, supplier_id=supplier, receipt_date=now.date(), total_cost=2, reference=f"ref-{i:03}", created_by=uuid4(), created_at=now))
            db.commit()
        self.actor = SimpleNamespace(business_id=self.a)
        self.counts = Counter()
        for name in ("checkout", "checkin", "before_cursor_execute"):
            event.listen(self.engine, name, lambda *args, key=name: self.counts.update([key]))
        for module in (customer_service, inventory_service, order_service, return_service, stock_receipt_service, report_service):
            self.enterContext(patch.object(module, "tenant_session", side_effect=lambda _: Session(self.engine)))

    def test_histories_have_stable_unique_pages_and_constant_budgets(self):
        for function, sql in ((order_service.get_orders, 2), (return_service.get_returns, 3), (stock_receipt_service.get_stock_receipts, 2)):
            with self.subTest(function=function.__name__):
                ids = []
                for offset, length in ((0, 25), (25, 25), (50, 1)):
                    self.counts.clear()
                    page = function(self.actor, limit=25, offset=offset, include_total=True)
                    self.assertEqual((page["total"], len(page["items"])), (51, length))
                    ids.extend(row["id"] for row in page["items"])
                    self.assertEqual(self.counts, {"checkout": 1, "checkin": 1, "before_cursor_execute": sql})
                self.assertEqual(len(set(ids)), 51)
                self.assertIsInstance(function(self.actor), list)
                self.assertEqual(len(function(self.actor, limit=100, include_total=True)["items"]), 51)

    def test_server_search_and_empty_results(self):
        for function, term in ((return_service.get_returns, "reason-050"), (stock_receipt_service.get_stock_receipts, "ref-050")):
            self.assertEqual(function(self.actor, search=term, include_total=True)["total"], 1)
            self.assertEqual(function(self.actor, search="absent", include_total=True)["total"], 0)

    def test_movements_and_inventory_report_counts(self):
        page = inventory_service.get_product_movements(self.product, self.actor, offset=50, include_total=True)
        self.assertEqual((page["total"], len(page["items"])), (51, 1))
        self.assertEqual(inventory_service.get_product_movements(self.product, self.actor, search="ref-050", include_total=True)["total"], 1)
        self.counts.clear()
        report = report_service.get_inventory_report(self.actor, include_total=True, search="sku-050", movement_offset=50)
        self.assertEqual(report["pagination"]["total"], 1)
        self.assertEqual(report["movement_pagination"]["total"], 51)
        self.assertEqual(len(report["movement_history"]), 1)
        self.assertEqual(report["total_products"], 51)
        self.assertEqual(report["inventory_value"]["total_inventory_value"], 102)
        self.assertEqual(self.counts, {"checkout": 1, "checkin": 1, "before_cursor_execute": 4})

    def test_customer_profile_metadata_and_isolation(self):
        page = customer_service.get_customer_profile(self.customer, self.actor, include_total=True, order_offset=50, return_offset=50)
        self.assertEqual(page["order_pagination"]["total"], 51)
        self.assertEqual(page["return_pagination"]["total"], 51)
        self.assertEqual(len(page["orders"]), 1)
        self.assertEqual(len(page["returns"]), 1)
        self.assertEqual(page["orders"][0]["payments"], [])
        from fastapi import HTTPException
        with self.assertRaises(HTTPException) as error:
            customer_service.get_customer_profile(self.customer, SimpleNamespace(business_id=self.b), include_total=True)
        self.assertEqual(error.exception.status_code, 404)
