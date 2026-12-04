import unittest
from types import SimpleNamespace
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.business import Business
from app.models.category import Category
from app.models.product import Product
from app.services import category_service, product_service


class TenantQueryTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        for model in (Business, Category, Product):
            model.__table__.create(self.engine)
        self.a, self.b = uuid4(), uuid4()
        self.category_a, self.category_b = uuid4(), uuid4()
        self.product_b = uuid4()
        with Session(self.engine) as db:
            db.add_all([
                Business(id=self.a, name="Tenant A"),
                Business(id=self.b, name="Tenant B"),
                Category(id=self.category_a, business_id=self.a, name="A category"),
                Category(id=self.category_b, business_id=self.b, name="B category"),
            ])
            db.flush()
            db.add(Product(
                id=self.product_b, business_id=self.b, category_id=self.category_b,
                name="B-only product", sku="B-1", barcode="B-1",
                cost_price=Decimal("1.00"), selling_price=Decimal("2.00"),
                tax_rate=Decimal("0"),
            ))
            db.commit()

    def tearDown(self):
        self.engine.dispose()

    def test_list_and_search_do_not_return_other_business(self):
        with patch.object(product_service, "tenant_session", lambda actor: Session(self.engine)):
            self.assertEqual(product_service.get_products_for_business(SimpleNamespace(business_id=self.a)), [])
            self.assertEqual(product_service.get_products_for_business(SimpleNamespace(business_id=self.a), search="B-only"), [])
            self.assertEqual(len(product_service.get_products_for_business(SimpleNamespace(business_id=self.b))), 1)

    def test_direct_id_and_related_category_are_denied(self):
        with patch.object(product_service, "tenant_session", lambda actor: Session(self.engine)):
            with self.assertRaises(HTTPException) as denied:
                product_service.archive_product(self.product_b, SimpleNamespace(business_id=self.a))
            self.assertEqual(denied.exception.status_code, 404)
            with self.assertRaises(HTTPException) as denied:
                product_service.create_product(
                    type("Input", (), {
                        "category_id": self.category_b, "name": "X", "sku": "X",
                        "barcode": "X", "cost_price": Decimal("1"),
                        "selling_price": Decimal("2"), "tax_rate": Decimal("0"),
                        "low_stock_threshold": 0,
                    })(), SimpleNamespace(business_id=self.a),
                )
            self.assertEqual(denied.exception.status_code, 404)
        with patch.object(category_service, "tenant_session", lambda actor: Session(self.engine)):
            self.assertEqual([row.id for row in category_service.get_categories_for_business(SimpleNamespace(business_id=self.a))], [self.category_a])


if __name__ == "__main__":
    unittest.main()
