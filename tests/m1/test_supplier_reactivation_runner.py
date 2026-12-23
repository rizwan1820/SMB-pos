"""The prepared PostgreSQL runner must fail before any unapproved connection."""
from contextlib import redirect_stderr
from io import StringIO
import os
from unittest import TestCase
from unittest.mock import patch
from tests.m1.run_local_supplier_reactivation_concurrency import main
from app.database.local_benchmark_guard import LocalBenchmarkError

ARGS = ["runner", "--supplier", "00000000-0000-0000-0000-000000000001",
        "--actor", "00000000-0000-0000-0000-000000000002",
        "--session", "00000000-0000-0000-0000-000000000003"]


class SupplierReactivationRunnerTests(TestCase):
    def test_explicit_transition_approval_required_before_preflight(self):
        with patch("sys.argv", ARGS), patch("psycopg.connect") as connect, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                main()
        self.assertEqual(error.exception.code, 2)
        connect.assert_not_called()

    def test_missing_local_environment_rejected_without_network(self):
        with patch("sys.argv", ARGS + ["--approve-synthetic-transition"]), patch.dict(os.environ, {}, clear=True), patch("psycopg.connect") as connect:
            with self.assertRaises(LocalBenchmarkError):
                main()
        connect.assert_not_called()

    def test_rollback_only_requires_guarded_environment_without_commit_approval(self):
        with patch("sys.argv", ARGS + ["--rollback-only"]), patch.dict(os.environ, {}, clear=True), patch("psycopg.connect") as connect:
            with self.assertRaises(LocalBenchmarkError):
                main()
        connect.assert_not_called()
