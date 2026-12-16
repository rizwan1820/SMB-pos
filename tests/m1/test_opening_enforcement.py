import importlib
from decimal import localcontext
from unittest import TestCase
from unittest.mock import patch

from pydantic import ValidationError
from app.schemas.product import ProductCreate
from app.services.posting import opening_fingerprint


class OpeningEnforcementTests(TestCase):
    def test_fingerprint_independent_of_decimal_context(self):
        payload = ProductCreate(name="Synthetic", opening_stock={
            "quantity": "123456789.123", "opening_unit_cost": "1234567890.12",
            "effective_date": "2026-12-16"})
        expected = opening_fingerprint(payload)
        with localcontext() as context:
            context.prec = 6
            self.assertEqual(opening_fingerprint(payload), expected)

    def test_equivalent_decimal_scale(self):
        def payload(quantity, cost):
            return ProductCreate(name="Synthetic", opening_stock={
                "quantity": quantity, "opening_unit_cost": cost,
                "effective_date": "2026-12-16"})
        self.assertEqual(opening_fingerprint(payload("1.000", "0.00")),
                         opening_fingerprint(payload("1", "-0")))

    def test_api_nonfinite_values_rejected(self):
        for field in ("quantity", "opening_unit_cost"):
            for value in ("NaN", "Infinity", "-Infinity"):
                data = dict(quantity="1", opening_unit_cost="0", effective_date="2026-12-16")
                data[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValidationError):
                    ProductCreate(name="Synthetic", opening_stock=data)

    def test_additive_insert_only_migration(self):
        migration = importlib.import_module("migrations.versions.1b2c3d4e5f60_enforce_new_opening_snapshots")
        self.assertEqual(migration.down_revision, "0a1b2c3d4e5f")
        with patch.object(migration.op, "execute") as execute:
            migration.upgrade()
        sql = "\n".join(call.args[0] for call in execute.call_args_list)
        self.assertIn("SECURITY INVOKER", sql)
        self.assertIn("BEFORE INSERT ON public.inventory_movements", sql)
        self.assertIn("'NaN', 'Infinity', '-Infinity'", sql)
        self.assertIn("NEW.opening_unit_cost < 0", sql)
        for prohibited in ("SECURITY DEFINER", "DISABLE", "UPDATE public.", "DELETE FROM", "ALTER TABLE"):
            self.assertNotIn(prohibited, sql)
        with self.assertRaises(RuntimeError):
            migration.downgrade()
