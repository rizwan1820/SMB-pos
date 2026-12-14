"""Offline guard/orchestration tests. These do not establish PostgreSQL results."""
import os
import unittest
from unittest.mock import MagicMock, patch

from sqlalchemy.engine import URL

from tests.m1 import dashboard_recovery_rehearsal as tool
from app.database import local_benchmark_guard as benchmark


class RecoveryToolingTests(unittest.TestCase):
    def target(self, **changes):
        values = dict(drivername="postgresql+psycopg", username=tool.MIGRATOR,
                      password="synthetic-only", host=tool.HOST, port=tool.PORT, database=tool.DATABASE)
        values.update(changes)
        return URL.create(**values)

    def test_only_exact_recovery_target_and_explicit_confirmation(self):
        with patch.dict(os.environ, {}, clear=True):
            for role in (tool.MIGRATOR, tool.RUNTIME):
                self.assertEqual(tool.check_target(self.target(username=role), role, tool.DATABASE).database, tool.DATABASE)
            for changes in ({"database": benchmark.DATABASE}, {"database": "postgres"},
                            {"host": "localhost"}, {"host": "db.synthetic.supabase.co"},
                            {"port": 5432}, {"username": "postgres"}, {"password": ""},
                            {"query": {"host": "elsewhere"}}, {"drivername": "postgresql"}):
                with self.subTest(fields=list(changes)), self.assertRaises(tool.RehearsalError):
                    tool.check_target(self.target(**changes), tool.MIGRATOR, tool.DATABASE)
            with self.assertRaises(tool.RehearsalError):
                tool.check_target(self.target(), tool.MIGRATOR, "")

    def test_other_modes_rejected_and_original_benchmark_guard_stays_narrow(self):
        for mode in ("LOCAL_BENCHMARK_MODE", "M0_TEST_MODE", "M0_RUNNER_TEST_MODE"):
            with patch.dict(os.environ, {mode: "1"}, clear=True), self.assertRaises(tool.RehearsalError):
                tool.check_target(self.target(), tool.MIGRATOR, tool.DATABASE)
        with patch.dict(os.environ, {"LOCAL_BENCHMARK_MODE": "1"}, clear=True):
            with self.assertRaises(benchmark.LocalBenchmarkError):
                benchmark.check_local_url(self.target(), tool.MIGRATOR)

    def test_rehearsal_transactions_always_roll_back_including_failure(self):
        for fails in (False, True):
            conn = MagicMock()
            try:
                with tool.rolled_back(conn):
                    if fails:
                        raise tool.RehearsalError("synthetic failure")
            except tool.RehearsalError:
                pass
            conn.begin.return_value.rollback.assert_called_once()
            conn.commit.assert_not_called()

    def test_revision_write_is_after_real_operations_and_injected_failure(self):
        conn, module = MagicMock(), MagicMock()
        module.revision = tool.HEAD
        with patch.object(tool.MigrationContext, "configure"), patch.object(tool, "Operations"):
            with self.assertRaisesRegex(tool.RehearsalError, "Injected post-write"):
                tool.apply_revision(conn, module, fail_after="operations")
            module.upgrade.assert_called_once()
            conn.execute.assert_not_called()
            with self.assertRaisesRegex(tool.RehearsalError, "Injected version-write"):
                tool.apply_revision(conn, module, fail_after="version")
            self.assertEqual(conn.execute.call_count, 2)
            conn.commit.assert_not_called()

    def test_real_alembic_operations_render_without_a_database(self):
        from io import StringIO
        output = StringIO()
        context = tool.MigrationContext.configure(dialect_name="postgresql", opts={
            "as_sql": True, "literal_binds": True, "output_buffer": output})
        with tool.Operations.context(context):
            tool.migration.upgrade()
        sql = output.getvalue()
        self.assertIn("Dashboard permission or Owner mapping conflict", sql)
        self.assertIn("WHERE r.is_owner AND p.name='report.dashboard'", sql)
        self.assertIn(str(tool.migration.PERMISSION_ID), sql)
        self.assertNotIn("DISABLE ROW LEVEL SECURITY", sql)

    def test_live_identity_guard_rejects_wrong_database_or_elevated_role(self):
        good = (tool.DATABASE, tool.RUNTIME, tool.HOST, tool.PORT, 170012, False, False, False, False, False)
        rows = [(name, tool.MIGRATOR, True) for name in ("roles", "role_permissions", "profiles", "permissions")]
        for changed in (good, (benchmark.DATABASE,) + good[1:], good[:5] + (True,) + good[6:]):
            conn = MagicMock()
            identity, owner, tables, elevated = [MagicMock() for _ in range(4)]
            identity.one.return_value = changed
            owner.scalar_one.return_value = tool.MIGRATOR
            tables.all.return_value = rows
            elevated.one.return_value = (False, False, False)
            conn.execute.side_effect = [identity, owner, tables, elevated]
            if changed == good:
                tool.verify_identity(conn, tool.RUNTIME)
            else:
                with self.assertRaises(tool.RehearsalError):
                    tool.verify_identity(conn, tool.RUNTIME)


if __name__ == "__main__":
    unittest.main()
