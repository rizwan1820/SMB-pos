import unittest
from uuid import uuid4

from pydantic import ValidationError

from app.schemas.product import ProductCreate, ProductUpdate


class ProductSkuValidationTests(unittest.TestCase):

    def setUp(self):
        self.payload = {
            "category_id": uuid4(),
            "name": "Test product",
            "barcode": "TEST-001",
            "cost_price": "100.00",
            "selling_price": "150.00",
            "tax_rate": "0",
            "low_stock_threshold": 0,
        }

    def test_missing_sku_requests_generation(self):
        self.assertIsNone(ProductCreate(**self.payload).sku)

    def test_null_sku_requests_generation(self):
        self.assertIsNone(
            ProductCreate(**self.payload, sku=None).sku
        )

    def test_blank_sku_requests_generation(self):
        for value in ("", " ", "   ", "\t\n"):
            with self.subTest(value=value):
                self.assertIsNone(
                    ProductCreate(**self.payload, sku=value).sku
                )

    def test_manual_sku_preserves_leading_zeros(self):
        product = ProductCreate(**self.payload, sku="  000123  ")
        self.assertEqual(product.sku, "000123")

    def test_manual_sku_preserves_case(self):
        product = ProductCreate(**self.payload, sku="AbC-001")
        self.assertEqual(product.sku, "AbC-001")

    def test_sku_length_limit(self):
        with self.assertRaises(ValidationError):
            ProductCreate(**self.payload, sku="A" * 101)

    def test_update_omitted_sku_is_unchanged(self):
        product = ProductUpdate(name="Updated product")
        self.assertNotIn("sku", product.model_dump(exclude_unset=True))

    def test_update_rejects_blank_and_null_sku(self):
        for value in (None, "", " ", "\t\n"):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    ProductUpdate(sku=value)

    def test_update_normalizes_manual_sku(self):
        product = ProductUpdate(sku="  AbC-001  ")
        self.assertEqual(product.sku, "AbC-001")

    def test_update_sku_length_limit(self):
        with self.assertRaises(ValidationError):
            ProductUpdate(sku="A" * 101)


class ProductSkuRecoveryTests(unittest.TestCase):

    def test_counter_recovery_uses_first_gap(self):
        from unittest.mock import MagicMock
        from app.services.product_sku import recover_product_sku

        db = MagicMock()
        db.execute.return_value.scalar_one_or_none.return_value = 151

        self.assertEqual(
            recover_product_sku(db, uuid4()),
            "SKU-000151",
        )
        self.assertEqual(db.execute.call_count, 1)
        sql = str(db.execute.call_args.args[0]).lower()
        self.assertIn("with recursive", sql)
        self.assertNotIn("max(number)", sql)
        self.assertNotIn("substring", sql)
        self.assertIn("lower(btrim(p.sku))", sql)

    def test_counter_recovery_rejects_exhaustion(self):
        from unittest.mock import MagicMock
        from fastapi import HTTPException
        from app.services.product_sku import recover_product_sku

        db = MagicMock()
        db.execute.return_value.scalar_one_or_none.return_value = None

        with self.assertRaises(HTTPException) as denied:
            recover_product_sku(db, uuid4())

        self.assertEqual(denied.exception.status_code, 409)


class ProductPagePermissionTests(unittest.TestCase):
    def test_verified_page_permissions_are_tenant_scoped_without_extra_checkout(self):
        from tests.m1.test_catalog_http_budget import CatalogHttpTests
        from app.models.permission import Permission
        from app.models.profile import Profile
        from app.models.role_permission import RolePermission

        fixture = CatalogHttpTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        tokens = list(fixture.tokens)
        for token, grant in zip(tokens, ("products.create", "products.update")):
            user_id, business_id = fixture.tokens[token]
            with fixture.factory.begin() as db:
                role_id = db.get(Profile, user_id).role_id
                permission = Permission(id=uuid4(), name=grant)
                db.add(permission)
                db.flush()
                db.add(RolePermission(business_id=business_id, role_id=role_id, permission_id=permission.id))
            response = fixture.request("/products?include_total=true&include_permissions=true", token)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["permissions"], [grant])
            self.assertEqual(fixture.counts["checkout"], 2)
            self.assertEqual(fixture.counts["checkin"], 2)
            self.assertEqual(fixture.counts["before_cursor_execute"], 7)


if __name__ == "__main__":
    unittest.main()
