import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.services import invoice_service as service


class InvoiceBudgetTests(unittest.TestCase):
    def test_detail_cost_and_amounts_at_two_sizes(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        for model in (service.Business, service.Customer, service.Order, service.Invoice,
                      service.OrderItem, service.Product, service.Payment):
            model.__table__.create(engine)
        tenant, other, product = uuid4(), uuid4(), uuid4()
        with Session(engine) as db:
            db.add(service.Business(id=tenant, name="Synthetic"))
            invoices = []
            for size in (1, 50):
                order, invoice = uuid4(), uuid4()
                amount = Decimal("2.37") * size
                db.add(service.Order(id=order, business_id=tenant, subtotal=amount,
                                     total_amount=amount, created_by=uuid4()))
                db.add(service.Invoice(id=invoice, order_id=order, business_id=tenant, invoice_number=str(size)))
                db.add(service.Payment(order_id=order, business_id=tenant, method="cash", amount=amount))
                for _ in range(size):
                    db.add(service.OrderItem(order_id=order, business_id=tenant, product_id=product,
                                             quantity=1, unit_price=Decimal("2.37"), line_total=Decimal("2.37")))
                invoices.append((invoice, size, amount))
            db.commit()
        statements = []
        event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
        with patch.object(service, "tenant_session", lambda actor: Session(engine)):
            for invoice, size, amount in invoices:
                statements.clear()
                result = service.get_invoice(invoice, SimpleNamespace(business_id=tenant))
                self.assertLessEqual(len(statements), 3)
                self.assertEqual(len(result["items"]), size)
                self.assertEqual(result["totals"]["total_amount"], amount)
                self.assertEqual(result["payment"]["amount"], amount)
                with self.assertRaises(HTTPException) as denied:
                    service.get_invoice(invoice, SimpleNamespace(business_id=other))
                self.assertEqual(denied.exception.status_code, 404)
