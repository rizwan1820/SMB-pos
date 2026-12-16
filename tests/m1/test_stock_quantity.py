from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.schemas.inventory import OpeningStockCreate, StockReceiveCreate, StockAdjustmentCreate
from app.schemas.order import CheckoutItem, CheckoutRequest
from app.schemas.return_schema import ReturnItemRequest
from app.schemas.stock_quantity import StockRoute
from app.schemas.stock_receipt import StockReceiptItemCreate
from app.services.return_service import calculate_return_amounts
from app.services.stock_receipt_service import money


class StockQuantityTests(TestCase):
    def test_all_writers(self):
        product = {"product_id": uuid4()}
        for model, fields in (
            (CheckoutItem, product), (OpeningStockCreate, dict(product, opening_unit_cost="0", effective_date="2026-12-16")), (StockReceiveCreate, product),
            (StockAdjustmentCreate, dict(product, adjustment_type="adjustment_out")),
            (StockReceiptItemCreate, dict(product, unit_cost="2.50")),
            (ReturnItemRequest, {"order_item_id": uuid4()}),
        ):
            for value in ("0.001", "1.2300", "99999999999.999"):
                with self.subTest(model=model, value=value):
                    self.assertEqual(model(quantity=value, **fields).quantity, Decimal(value))
            for value in ("0", "-0.001", "1e-1000", "100000000000", "99999999999.99900000001", "0.0004", "NaN"):
                with self.subTest(model=model, value=value), self.assertRaises(ValidationError):
                    model(quantity=value, **fields)

    def test_operation_specific_rules(self):
        product = uuid4()
        with self.assertRaises(ValidationError):
            CheckoutRequest(payment_method="cash", items=[
                dict(product_id=product, quantity=q) for q in ("99999999999.999", "0.001")])
        for reason in ("damaged", "lost"):
            with self.assertRaises(ValidationError):
                StockAdjustmentCreate(product_id=product, quantity="0.001", adjustment_type=reason)
            adjustment = StockAdjustmentCreate(product_id=product, quantity="0.001", adjustment_type=reason, notes="Test")
            self.assertEqual(adjustment.quantity, Decimal("0.001"))

    def test_http_json_number_preserves_source_digits(self):
        app = FastAPI()
        app.router.route_class = StockRoute
        accepted = []

        @app.post("/stock")
        def stock(body: OpeningStockCreate):
            accepted.append(body.quantity)
            return "accepted"

        with TestClient(app) as client:
            for value, status in (("NaN", 422), ("Infinity", 422), ("-Infinity", 422), ("1e999", 422), ("99999999999.999000001", 422), ("0.10000000000000000001", 422),
                                  ("99999999999.999", 200), ("1e-3", 200)):
                payload = '{"product_id":"%s","quantity":%s,"opening_unit_cost":"0","effective_date":"2026-12-16"}' % (uuid4(), value)
                response = client.post("/stock", content=payload, headers={"content-type": "application/json"})
                self.assertEqual(response.status_code, status)
        self.assertEqual(accepted, [Decimal("99999999999.999"), Decimal("0.001")])

    def test_receipt_json_cost_and_fractional_refunds_reconcile(self):
        app = FastAPI()
        app.router.route_class = StockRoute

        @app.post("/line")
        def receipt_line(body: StockReceiptItemCreate):
            return str(money(body.unit_cost) * body.quantity)

        with TestClient(app) as client:
            for raw in ('"1.00499999999999999999"', '1.00499999999999999999'):
                payload = '{"product_id":"%s","quantity":0.125,"unit_cost":%s}' % (uuid4(), raw)
                result = client.post("/line", content=payload, headers={"content-type": "application/json"})
                self.assertEqual(Decimal(result.json()), Decimal("0.125"))

        sale = SimpleNamespace(quantity=Decimal("0.003"), discount_amount=Decimal("0.01"),
                               tax_amount=Decimal("0.02"), line_total=Decimal("0.10"))
        totals = dict.fromkeys(("quantity", "discount_amount", "tax_amount", "line_total"), Decimal(0))
        for _ in range(3):
            portion = calculate_return_amounts(sale, Decimal("0.001"), totals)
            totals["quantity"] += Decimal("0.001")
            for field, amount in portion.items():
                totals[field] += amount
        for field, total in totals.items():
            self.assertEqual(total, getattr(sale, field))
