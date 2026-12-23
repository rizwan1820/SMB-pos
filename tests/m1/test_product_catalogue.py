import unittest
from decimal import Decimal

from pydantic import ValidationError
from app.schemas.product import ProductCreate, ProductUpdate


class ProductCatalogueValidationTests(unittest.TestCase):
    def test_name_only(self):
        product = ProductCreate(name="Test product")
        self.assertIsNone(product.category_id)
        self.assertIsNone(product.barcode)
        self.assertIsNone(product.sku)
        self.assertEqual(product.cost_price, Decimal("0"))
        self.assertEqual(product.selling_price, Decimal("0"))
        self.assertEqual(product.tax_rate, Decimal("0"))

    def test_blank_name_rejected(self):
        for name in ("", " ", chr(9), chr(10)):
            with self.subTest(name=repr(name)):
                with self.assertRaises(ValidationError):
                    ProductCreate(name=name)
                with self.assertRaises(ValidationError):
                    ProductUpdate(name=name)

    def test_name_normalization(self):
        self.assertEqual(
            ProductCreate(name="  Test  ").name, "Test"
        )

    def test_optional_barcode(self):
        for barcode in (None, "", " "):
            self.assertIsNone(
                ProductCreate(name="Test", barcode=barcode).barcode
            )

    def test_barcode_preserves_leading_zeros(self):
        self.assertEqual(
            ProductCreate(name="Test", barcode=" 00123 ").barcode,
            "00123",
        )

    def test_decimal_threshold(self):
        product = ProductCreate(
            name="Test", low_stock_threshold="1.125"
        )
        self.assertEqual(
            product.low_stock_threshold, Decimal("1.125")
        )

    def test_excess_quantity_precision_rejected(self):
        with self.assertRaises(ValidationError):
            ProductCreate(
                name="Test", low_stock_threshold="1.0001"
            )

    def test_clear_optional_fields(self):
        product = ProductUpdate(category_id=None, barcode=None)
        self.assertEqual(
            product.model_dump(exclude_unset=True),
            {"category_id": None, "barcode": None},
        )

    def test_omitted_fields_unchanged(self):
        self.assertEqual(
            ProductUpdate().model_dump(exclude_unset=True), {}
        )

    def test_explicit_null_required_fields_rejected(self):
        for field in (
            "name", "cost_price", "selling_price",
            "tax_rate", "status", "low_stock_threshold",
        ):
            with self.subTest(field=field):
                with self.assertRaises(ValidationError):
                    ProductUpdate(**{field: None})

    def test_price_precision(self):
        with self.assertRaises(ValidationError):
            ProductCreate(name="Test", cost_price="1.001")
        with self.assertRaises(ValidationError):
            ProductUpdate(cost_price="1.001")


if __name__ == "__main__":
    unittest.main()
