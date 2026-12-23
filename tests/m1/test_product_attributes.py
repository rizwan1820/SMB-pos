import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.schemas.product import ProductCreate, ProductUpdate
from app.services.product_service import (
    PRODUCT_ATTRIBUTES,
    validate_product_attributes,
    is_barcode_conflict,
)


class ProductAttributeTests(unittest.TestCase):
    def test_name_only(self):
        product = ProductCreate(name="Test")
        for field in PRODUCT_ATTRIBUTES:
            self.assertIsNone(getattr(product, field))

    def test_all_attribute_ids(self):
        values = {
            field: uuid4()
            for field in PRODUCT_ATTRIBUTES
        }
        product = ProductCreate(name="Test", **values)
        for field, value in values.items():
            self.assertEqual(getattr(product, field), value)

    def test_optional_text_normalization(self):
        product = ProductCreate(
            name="Test",
            description="  Description  ",
            model_number="  001  ",
            manufacturer_reference=" ",
        )
        self.assertEqual(product.description, "Description")
        self.assertEqual(product.model_number, "001")
        self.assertIsNone(product.manufacturer_reference)

    def test_wholesale_decimal(self):
        product = ProductCreate(
            name="Test", wholesale_price="125.50"
        )
        self.assertEqual(
            product.wholesale_price, Decimal("125.50")
        )

    def test_invalid_wholesale_prices(self):
        for value in ("-1", "1.001", "10000000000"):
            with self.assertRaises(ValidationError):
                ProductCreate(
                    name="Test", wholesale_price=value
                )
            with self.assertRaises(ValidationError):
                ProductUpdate(wholesale_price=value)

    def test_clear_optional_attributes(self):
        values = {
            field: None
            for field in PRODUCT_ATTRIBUTES
        }
        values["wholesale_price"] = None
        update = ProductUpdate(**values)
        self.assertEqual(
            update.model_dump(exclude_unset=True),
            values,
        )

    def test_omitted_attributes_unchanged(self):
        update = ProductUpdate(name="Updated")
        self.assertEqual(
            update.model_dump(exclude_unset=True),
            {"name": "Updated"},
        )

    def test_invalid_status(self):
        with self.assertRaises(ValidationError):
            ProductUpdate(status="unknown")

    def test_no_attribute_queries_for_name_only(self):
        db = MagicMock()
        validate_product_attributes(db, uuid4(), {})
        db.query.assert_not_called()

    def test_missing_or_inactive_attributes_rejected(self):
        for field in PRODUCT_ATTRIBUTES:
            db = MagicMock()
            query = db.query.return_value
            query.filter.return_value.with_for_update.return_value.first.return_value = None

            with self.assertRaises(HTTPException) as error:
                validate_product_attributes(
                    db, uuid4(), {field: uuid4()}
                )

            self.assertEqual(error.exception.status_code, 404)

    def test_valid_attributes_accepted(self):
        db = MagicMock()
        query = db.query.return_value
        query.filter.return_value.with_for_update.return_value.first.return_value = object()

        validate_product_attributes(
            db, uuid4(),
            {field: uuid4() for field in PRODUCT_ATTRIBUTES},
        )

        self.assertEqual(db.query.call_count, 5)

    def test_barcode_conflict_detection(self):
        original = Exception("duplicate")
        original.sqlstate = "23505"
        original.diag = SimpleNamespace(
            constraint_name="uq_products_business_active_barcode"
        )

        error = IntegrityError("insert", {}, original)
        self.assertTrue(is_barcode_conflict(error))

        original.diag.constraint_name = (
            "uq_products_business_normalized_sku"
        )
        self.assertFalse(is_barcode_conflict(error))
