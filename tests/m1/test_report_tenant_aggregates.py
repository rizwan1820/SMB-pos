import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.business import Business
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.refund import Refund
from app.models.permission import Permission
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.schemas.report import ReportRange
from app.services import report_service


class ReportTenantAggregateTests(unittest.TestCase):
    def grant_dashboard(self, engine, businesses):
        actors = {}
        with Session(engine) as db:
            permission = uuid4()
            db.add(Permission(id=permission, name="report.dashboard"))
            for business in businesses:
                role = uuid4()
                db.add(Role(id=role, business_id=business, name="Synthetic"))
                db.add(RolePermission(business_id=business, role_id=role, permission_id=permission))
                actors[business] = SimpleNamespace(business_id=business, role_id=role, is_platform_admin=False)
            db.commit()
        return actors

    def test_dashboard_totals_exclude_other_business(self):
        engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        try:
            for model in (Business, Product, InventoryMovement, Order, OrderItem, Refund, Role, Permission, RolePermission):
                model.__table__.create(engine)
            business_a, business_b = uuid4(), uuid4()
            now = datetime.now(timezone.utc)
            with Session(engine) as db:
                db.add_all([Business(id=business_a, name="Synthetic A"), Business(id=business_b, name="Synthetic B")])
                db.flush()
                order_a, order_b = uuid4(), uuid4()
                db.add_all([
                    Order(id=order_a, business_id=business_a, subtotal=Decimal("10.00"), total_amount=Decimal("10.00"), created_by=uuid4(), created_at=now),
                    Order(id=order_b, business_id=business_b, subtotal=Decimal("90.00"), total_amount=Decimal("90.00"), created_by=uuid4(), created_at=now),
                    Refund(return_id=uuid4(), order_id=order_a, business_id=business_a, method="cash", amount=Decimal("2.00"), created_at=now),
                    Refund(return_id=uuid4(), order_id=order_b, business_id=business_b, method="cash", amount=Decimal("40.00"), created_at=now),
                ])
                db.commit()
            actors = self.grant_dashboard(engine, (business_a, business_b))
            statements = []
            event.listen(engine, "before_cursor_execute", lambda conn, cursor, statement, parameters, context, many: statements.append(statement))
            with patch.object(report_service, "tenant_session", lambda actor: Session(engine)):
                a = report_service.get_dashboard(ReportRange.today, None, None, actors[business_a])
                b = report_service.get_dashboard(ReportRange.today, None, None, actors[business_b])
            self.assertEqual((a["total_sales"], a["total_refunds"], a["net_sales"], a["order_count"]),
                             (Decimal("10.00"), Decimal("2.00"), Decimal("8.00"), 1))
            self.assertEqual((b["total_sales"], b["total_refunds"], b["net_sales"], b["order_count"]),
                             (Decimal("90.00"), Decimal("40.00"), Decimal("50.00"), 1))
            self.assertEqual(len(statements), 4, "Each tenant uses one permission SELECT and one aggregate SELECT")
        finally:
            engine.dispose()

    def test_dashboard_preserves_quantity_date_status_and_low_stock_semantics(self):
        engine = create_engine("sqlite+pysqlite:///:memory:")
        try:
            for model in (Business, Product, InventoryMovement, Order, OrderItem, Refund, Role, Permission, RolePermission):
                model.__table__.create(engine)
            a, b, empty = uuid4(), uuid4(), uuid4()
            now = datetime.now(timezone.utc)
            with Session(engine) as db:
                db.add_all([Business(id=identifier, name="Synthetic") for identifier in (a, b, empty)])
                product_a, archived, product_b = uuid4(), uuid4(), uuid4()
                for identifier, business, status in ((product_a, a, "active"), (archived, a, "archived"), (product_b, b, "active")):
                    db.add(Product(id=identifier, business_id=business, category_id=uuid4(), name="Synthetic", sku=str(identifier), barcode=str(identifier), cost_price=Decimal("1.00"), selling_price=Decimal("2.00"), tax_rate=Decimal("0"), low_stock_threshold=2, status=status))
                db.flush()
                for business, status, when, amount, quantity in (
                    (a, "completed", now, "10.25", "1.250"),
                    (a, "completed", now, "20.50", "2.125"),
                    (a, "cancelled", now, "99.00", "50"),
                    (a, "completed", now - timedelta(days=3), "99.00", "50"),
                    (b, "completed", now, "999.00", "100"),
                ):
                    order = uuid4()
                    db.add(Order(id=order, business_id=business, status=status, subtotal=Decimal(amount), total_amount=Decimal(amount), created_by=uuid4(), created_at=when))
                    db.add(OrderItem(order_id=order, product_id=product_a if business == a else product_b, quantity=Decimal(quantity), unit_price=Decimal("1"), line_total=Decimal(amount)))
                # An inconsistent other-tenant movement must not change A's low stock.
                db.add(InventoryMovement(business_id=b, product_id=product_a, movement_type="test", quantity=Decimal("100"), created_by=uuid4()))
                for business, status, when, amount in ((a, "completed", now, "1.25"), (a, "pending", now, "100"), (a, "completed", now - timedelta(days=3), "100"), (b, "completed", now, "100")):
                    db.add(Refund(return_id=uuid4(), order_id=uuid4(), business_id=business, status=status, method="cash", amount=Decimal(amount), created_at=when))
                db.commit()
            actors = self.grant_dashboard(engine, (a, empty))
            with patch.object(report_service, "tenant_session", lambda actor: Session(engine)):
                result = report_service.get_dashboard(ReportRange.today, None, None, actors[a])
                zero = report_service.get_dashboard(ReportRange.today, None, None, actors[empty])
            self.assertEqual(result, {"total_sales": Decimal("30.75"), "order_count": 2, "total_refunds": Decimal("1.25"), "net_sales": Decimal("29.50"), "products_sold": Decimal("3.375"), "average_order_value": Decimal("15.375"), "low_stock_count": 1})
            self.assertTrue(all(value == 0 for value in zero.values()))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
