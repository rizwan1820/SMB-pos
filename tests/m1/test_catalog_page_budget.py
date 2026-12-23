from tests.m1.sqlite_supplier_codes import install_supplier_codes
from datetime import date
from collections import Counter
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.base import Base
from app.models.app_session import AppSession
from app.models.business import Business
from app.models.category import Category
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.models.profile import Profile
from app.models.role import Role
from app.models.supplier import Supplier
from app.schemas.stock_receipt import StockReceiptCreate
from app.schemas.inventory import StockAdjustmentCreate
from app.services import inventory_service, product_service, report_service, stock_receipt_service


class CatalogBudgetTests(TestCase):
    def test_page_totals_exact_barcode_and_tenant_boundary(self):
        engine = create_engine("sqlite://")
        self.addCleanup(install_supplier_codes(engine))
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        a, b, employee = uuid4(), uuid4(), uuid4()
        with Session(engine) as db:
            for tenant, size in ((a, 51), (b, 2)):
                category = uuid4()
                db.add(Business(id=tenant, name="Synthetic"))
                db.add(Category(id=category, name="C", business_id=tenant))
                for n in range(size):
                    product = uuid4()
                    db.add(Product(id=product, business_id=tenant, category_id=category,
                                   name=f"scanner match {n:04}", sku=str(n), barcode="scanner" if n == 50 else str(n),
                                   cost_price=Decimal("2.35"), selling_price=3, tax_rate=0))
                    db.add(InventoryMovement(business_id=tenant, product_id=product, quantity=2,
                                             movement_type="opening", created_by=employee))
            db.commit()
        counts = Counter()
        event.listen(engine, "checkout", lambda *_: counts.update(["checkout"]))
        event.listen(engine, "before_cursor_execute", lambda *_: counts.update(["sql"]))
        actor = SimpleNamespace(business_id=a)
        with patch.object(report_service, "tenant_session", lambda _: Session(engine)):
            for offset, length in [(0, 25), (50, 1), (75, 0)]:
                counts.clear()
                data = report_service.get_inventory_report(actor, 25, offset)
                self.assertEqual(counts, {"sql": 2, "checkout": 1})
                self.assertEqual(len(data["current_inventory"]), length)
                self.assertEqual(data["total_products"], 51)
                self.assertEqual(data["inventory_value"]["total_inventory_value"], Decimal("239.70"))
        with patch.object(product_service, "tenant_session", lambda _: Session(engine)):
            counts.clear()
            data = product_service.get_products_for_business(actor, search="scanner", limit=25)
            self.assertEqual(counts, {"sql": 1, "checkout": 1})
            self.assertEqual((len(data), data[0].barcode), (25, "scanner"))
            later = product_service.get_products_for_business(actor, limit=25, offset=50)
            self.assertEqual(later[0].id, data[0].id)

    def test_receipt_reads_do_not_grow_with_line_count(self):
        engine = create_engine("sqlite://")
        self.addCleanup(install_supplier_codes(engine))
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        business, role, employee, supplier, category = [uuid4() for _ in range(5)]
        products = [uuid4() for _ in range(12)]
        with Session(engine) as db:
            db.add_all([Business(id=business, name="Synthetic"), Role(id=role, business_id=business, name="Test"),
                        Profile(id=employee, business_id=business, role_id=role, name="Tester"),
                        Supplier(id=supplier, business_id=business, name="Test supplier", contact_person="Tester", phone="0", email="test@example.invalid", address="Test"),
                        Category(id=category, business_id=business, name="Test category")])
            db.add_all(Product(id=product, business_id=business, category_id=category, name=str(index),
                               sku=str(index), barcode=str(index), cost_price=1, selling_price=2, tax_rate=0)
                       for index, product in enumerate(products))
            db.commit()
        counts = Counter()
        event.listen(engine, "checkout", lambda *_: counts.update(["checkout"]))
        event.listen(engine, "before_cursor_execute",
                     lambda conn, cursor, sql, *args: counts.update(["read"]) if sql.startswith("SELECT") else None)
        actor = SimpleNamespace(id=employee, business_id=business)
        with patch.object(stock_receipt_service, "tenant_session", lambda _: Session(engine)):
            for size in (1, 12):
                payload = StockReceiptCreate(supplier_id=supplier, receipt_date=date(2026, 1, 1), items=[
                    dict(product_id=p, quantity="1.250", unit_cost="2.00") for p in products[:size]])
                counts.clear()
                result = stock_receipt_service.create_stock_receipt(payload, actor)
                self.assertEqual(counts, {"read": 4, "checkout": 1})
                self.assertEqual(result["total_cost"], size * Decimal("2.50"))
                with Session(engine) as db:
                    moves = db.query(InventoryMovement).filter_by(stock_receipt_id=result["id"]).all()
                    self.assertEqual({(m.stock_receipt_item_id, m.quantity) for m in moves},
                                     {(line["id"], line["quantity"]) for line in result["items"]})

        with patch.object(inventory_service, "tenant_session", lambda _: Session(engine)):
            counts.clear()
            result = inventory_service.adjust_stock(StockAdjustmentCreate(
                product_id=products[0], adjustment_type="adjustment_out", quantity="0.125"), actor)
            self.assertEqual(counts, {"read": 2, "checkout": 1})
            self.assertEqual(result.quantity, Decimal("-0.125"))
            self.assertIsNotNone(result.created_at)
            counts.clear()
            self.assertEqual(inventory_service.get_product_stock(products[0], actor)["current_stock"], Decimal("2.375"))
            self.assertEqual(counts, {"read": 1, "checkout": 1})
