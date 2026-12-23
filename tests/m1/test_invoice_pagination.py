"""Synthetic in-memory service regression; does not establish PostgreSQL RLS."""
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from uuid import UUID

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.payment import Payment
from app.services import invoice_service


def fixture_id(value):
    return UUID(int=(0xabcdef << 104) + value)


class InvoicePaginationTests(TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        self.addCleanup(self.engine.dispose)
        for model in (Customer, Order, Invoice, Payment):
            model.__table__.create(self.engine)
        self.actor = SimpleNamespace(business_id=fixture_id(1))
        now = datetime(2026, 12, 15, tzinfo=timezone.utc)
        with Session(self.engine) as db:
            for tenant in (1, 2):
                for i in range(3):
                    key = fixture_id(tenant * 100 + i)
                    db.add(Order(id=key, business_id=fixture_id(tenant), created_by=fixture_id(10),
                                 subtotal=Decimal("20"), total_amount=Decimal("20"), created_at=now))
                    db.add(Invoice(id=key, business_id=fixture_id(tenant), order_id=key,
                                   invoice_number=f"SYNTHETIC-{i}", invoice_date=now, created_at=now))
                    for j in range(i):
                        db.add(Payment(id=fixture_id(tenant * 1000 + i * 10 + j), business_id=fixture_id(tenant),
                                       order_id=key, method=("cash", "bank_transfer")[j],
                                       status=("completed", "pending")[j], amount=Decimal("10"), created_at=now))
            # Deliberately inconsistent foreign tenant payment must never leak.
            db.add(Payment(business_id=fixture_id(2), order_id=fixture_id(100), method="foreign",
                           amount=Decimal("1"), status="pending", created_at=now))
            db.commit()
        self.counts = {"sql": 0, "checkout": 0, "checkin": 0}
        for name, key in (("before_cursor_execute", "sql"), ("checkout", "checkout"), ("checkin", "checkin")):
            event.listen(self.engine, name, lambda *args, key=key: self.counts.__setitem__(key, self.counts[key] + 1))
        self.enterContext(patch.object(invoice_service, "tenant_session", side_effect=lambda _: Session(self.engine)))

    def test_unique_pages_and_paired_payments(self):
        pages = [invoice_service.get_invoices(self.actor, include_total=True, limit=1, offset=i) for i in range(3)]
        self.assertEqual([p["total"] for p in pages], [3, 3, 3])
        self.assertEqual(len({p["items"][0]["id"] for p in pages}), 3)
        self.assertEqual([len(p["items"][0]["payments"]) for p in pages], [0, 1, 2])
        self.assertEqual([(p["method"], p["status"]) for p in pages[2]["items"][0]["payments"]],
                         [("cash", "completed"), ("bank_transfer", "pending")])
        self.assertTrue(all(p["items"][0]["total_amount"] == Decimal("20") for p in pages))
        self.assertEqual(self.counts, {"sql": 9, "checkout": 3, "checkin": 3})

    def test_empty_out_of_range_and_maximum_page(self):
        page = invoice_service.get_invoices(self.actor, include_total=True, limit=100, offset=100)
        self.assertEqual(page, {"items": [], "total": 3, "limit": 100, "offset": 100})
        self.assertEqual(self.counts["sql"], 2)
        page = invoice_service.get_invoices(self.actor, include_total=True, search="absent")
        self.assertEqual(page["total"], 0)

    def test_search_and_tenant_isolation(self):
        page = invoice_service.get_invoices(self.actor, include_total=True, search="SYNTHETIC-2")
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"][0]["id"], fixture_id(102))
        self.assertEqual(len(page["items"][0]["payments"]), 2)

    def test_legacy_contract_is_unchanged(self):
        rows = invoice_service.get_invoices(self.actor)
        self.assertIsInstance(rows, list)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all("payment_method" in row and "payment_status" in row and "payments" not in row for row in rows))
        self.assertEqual(self.counts["sql"], 1)

    def test_count_failure_closes_connection(self):
        def fail_count(conn, cursor, statement, *args):
            if "count(" in statement.lower():
                raise RuntimeError("synthetic count failure")
        event.listen(self.engine, "before_cursor_execute", fail_count)
        with self.assertRaisesRegex(RuntimeError, "synthetic count failure"):
            invoice_service.get_invoices(self.actor, include_total=True)
        self.assertEqual(self.counts["checkout"], self.counts["checkin"])
