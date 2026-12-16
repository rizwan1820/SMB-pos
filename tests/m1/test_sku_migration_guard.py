from unittest import TestCase
from unittest.mock import MagicMock
from app.database.sku_migration_guard import prevent_unsafe_initial_sku_seed


class SkuMigrationGuardTests(TestCase):
    def test_empty_install_has_no_seed_and_needs_no_product_scan(self):
        conn = MagicMock()
        conn.execute.return_value.one.return_value = (None, None)
        prevent_unsafe_initial_sku_seed(conn)
        self.assertEqual(conn.execute.call_count, 1)

    def test_existing_counters_are_never_reset_or_reseeded(self):
        conn = MagicMock()
        conn.execute.return_value.one.return_value = ("products", "product_sku_counters")
        prevent_unsafe_initial_sku_seed(conn)
        self.assertEqual(conn.execute.call_count, 1)

    def test_unsafe_populated_seed_stops_before_migration(self):
        conn = MagicMock()
        conn.execute.return_value.one.return_value = ("products", None)
        conn.execute.return_value.scalar_one.return_value = True
        with self.assertRaisesRegex(RuntimeError, "Unsafe historical SKU"):
            prevent_unsafe_initial_sku_seed(conn)
        statements = [str(call.args[0]) for call in conn.execute.call_args_list]
        self.assertIn("row_security = off", statements[1])
        self.assertIn("LOCK TABLE", statements[2])
        self.assertIn("max(number) <> count(*)", statements[3])
        self.assertFalse(any("UPDATE " in sql or "DELETE " in sql for sql in statements))

    def test_contiguous_prefix_can_use_immutable_seed(self):
        conn = MagicMock()
        conn.execute.return_value.one.return_value = ("products", None)
        conn.execute.return_value.scalar_one.return_value = False
        prevent_unsafe_initial_sku_seed(conn)
        self.assertEqual(conn.execute.call_count, 4)
