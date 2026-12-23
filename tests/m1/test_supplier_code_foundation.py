"""Offline PostgreSQL migration-contract tests; no database connections."""
import importlib
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from alembic.migration import MigrationContext
from alembic.operations import Operations


class SupplierCodeFoundationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.migration = importlib.import_module(
            "migrations.versions.23d49a8b6e10_supplier_code_foundation")
        output = StringIO()
        context = MigrationContext.configure(dialect_name="postgresql", opts={
            "as_sql": True, "output_buffer": output,
        })
        with patch.object(cls.migration, "op", Operations(context)):
            cls.migration.upgrade()
        cls.sql = output.getvalue()

    def test_additive_parent(self):
        self.assertEqual(self.migration.down_revision, "01c58d37578a")
        self.assertIn("ADD COLUMN supplier_code varchar(23)", self.sql)
        self.assertNotIn("DROP TABLE", self.sql)

    def test_complete_deterministic_backfill(self):
        backfill = self.sql.split("WITH numbered AS", 1)[1].split("CREATE FUNCTION", 1)[0]
        self.assertIn("PARTITION BY business_id ORDER BY created_at NULLS LAST, id", backfill)
        self.assertNotIn("status", backfill)
        self.assertIn("s.business_id = n.business_id AND s.id = n.id", backfill)
        self.assertLess(self.sql.index("row_security = off"), self.sql.index("WITH numbered AS"))
        self.assertLess(self.sql.index("ACCESS EXCLUSIVE MODE"), self.sql.index("WITH numbered AS"))

    def test_atomic_counter_no_runtime_scan(self):
        allocation = self.sql.split("CREATE FUNCTION public.allocate_supplier_code()", 1)[1].split("CREATE FUNCTION", 1)[0]
        self.assertIn("ON CONFLICT (business_id) DO UPDATE", allocation)
        self.assertIn("RETURNING last_value INTO allocated", allocation)
        self.assertNotIn("FROM public.suppliers", allocation)
        self.assertNotIn("count(", allocation.lower())
        self.assertNotIn("max(", allocation.lower())
        self.assertNotIn("nextval", allocation.lower())
        self.assertNotIn("COMMIT", allocation)

    def test_owner_only_backfill_window_restores_force_before_triggers(self):
        lock = self.sql.index("LOCK TABLE public.suppliers IN ACCESS EXCLUSIVE MODE")
        relax = self.sql.index("ALTER TABLE public.suppliers NO FORCE ROW LEVEL SECURITY")
        backfill = self.sql.index("WITH numbered AS")
        seed = self.sql.index("SELECT business_id, count(*)")
        restore = self.sql.index("ALTER TABLE public.suppliers FORCE ROW LEVEL SECURITY")
        trigger = self.sql.index("CREATE FUNCTION public.allocate_supplier_code()")
        self.assertTrue(lock < relax < backfill < seed < restore < trigger)
        self.assertNotIn("DISABLE ROW LEVEL SECURITY", self.sql)
        self.assertNotIn("COMMIT", self.sql)
        self.assertNotIn("CREATE POLICY suppliers", self.sql)

    def test_allocator_reads_match_existing_identity_rls(self):
        policies = importlib.import_module(
            "migrations.versions.c83d4e5f6071_enforce_tenant_rls")
        self.assertIn("id =", policies.ROOT_ROW)
        self.assertIn(policies.TENANT, policies.ROOT_ROW)
        self.assertIn("business_id =", policies.PROFILE_ROW)
        self.assertIn(policies.ACTOR, policies.PROFILE_ROW)
        self.assertIn("p.id=actor_id AND p.business_id = tenant_id", self.sql)
        self.assertIn("b.id=p.business_id", self.sql)
        for table in ("profiles", "businesses"):
            self.assertIn(f"has_table_privilege(current_user,'public.{table}','SELECT')", self.sql)

    def test_format_exhaustion_and_explicit_code_rejection(self):
        self.assertIn("NEW.supplier_code IS NOT NULL", self.sql)
        self.assertIn("last_value < 9223372036854775807", self.sql)
        self.assertIn("IF allocated IS NULL", self.sql)
        self.assertIn("greatest(6,length(allocated::text))", self.sql)
        self.assertIn("UNIQUE (business_id, supplier_code)", self.sql)
        self.assertIn("ALTER COLUMN supplier_code SET NOT NULL", self.sql)

    def test_immutable_identity_and_reservation(self):
        for field in ("supplier_code", "business_id", "id"):
            self.assertIn(f"NEW.{field} IS DISTINCT FROM OLD.{field}", self.sql)
        self.assertIn("BEFORE UPDATE OR DELETE ON public.suppliers", self.sql)
        self.assertIn("BEFORE TRUNCATE ON public.suppliers", self.sql)
        self.assertIn("BEFORE TRUNCATE ON public.supplier_code_counters", self.sql)
        self.assertIn("NEW.last_value::numeric <> OLD.last_value::numeric + 1", self.sql)

    def test_rls_and_least_privilege(self):
        self.assertIn("FORCE ROW LEVEL SECURITY", self.sql)
        self.assertIn("app.actor_id", self.sql)
        self.assertIn("app.business_id", self.sql)
        self.assertIn("AND last_value=1", self.sql)
        self.assertNotIn("GRANT SELECT, INSERT", self.sql)
        self.assertIn("SECURITY DEFINER", self.sql)
        self.assertEqual(self.sql.count("SECURITY INVOKER"), 2)
        self.assertNotIn("DISABLE", self.sql)
        self.assertNotIn("GRANT ALL", self.sql)

    def test_allocator_is_only_attached_supplier_trigger(self):
        allocation = self.sql.split("CREATE FUNCTION public.allocate_supplier_code()", 1)[1].split("CREATE FUNCTION", 1)[0]
        for required in ("TG_RELID", "'public.suppliers'::regclass", "TG_OP", "TG_WHEN", "TG_LEVEL", "TG_NAME", "pg_trigger_depth()"):
            self.assertIn(required, allocation)
        self.assertIn("SET search_path = pg_catalog", allocation)
        self.assertIn("SET row_security = on", allocation)
        self.assertNotIn("GRANT EXECUTE ON FUNCTION public.allocate_supplier_code()", self.sql)

    def test_context_is_checked_before_counter_mutation(self):
        allocation = self.sql.split("CREATE FUNCTION public.allocate_supplier_code()", 1)[1].split("CREATE FUNCTION", 1)[0]
        self.assertIn("NEW.business_id IS DISTINCT FROM tenant_id", allocation)
        self.assertIn("actor_id IS NULL", allocation)
        self.assertIn("p.business_id = tenant_id", allocation)
        self.assertLess(allocation.index("NEW.business_id IS DISTINCT FROM tenant_id"),
                        allocation.index("INSERT INTO public.supplier_code_counters"))

    def test_restricted_existing_owner_and_effective_acl_preflight(self):
        self.assertIn("rolbypassrls", self.sql)
        self.assertIn("rolcreaterole", self.sql)
        self.assertIn("pg_has_role", self.sql)
        self.assertIn("has_any_column_privilege", self.sql)
        self.assertIn("has_function_privilege", self.sql)
        self.assertNotIn("CREATE ROLE", self.sql)
        self.assertLess(self.sql.index("rolbypassrls"), self.sql.index("ADD COLUMN supplier_code"))

    def test_no_api_or_idempotency_rewrite(self):
        self.assertNotIn("UPDATE public.master_data_requests", self.sql)
        self.assertNotIn("ALTER TABLE public.master_data_requests", self.sql)
        # Only a real supplier INSERT allocates; a saved replay bypasses INSERT.
        self.assertIn("BEFORE INSERT ON public.suppliers", self.sql)

    def test_no_automatic_downgrade(self):
        with self.assertRaises(RuntimeError):
            self.migration.downgrade()
