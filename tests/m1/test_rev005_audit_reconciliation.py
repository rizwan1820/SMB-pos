"""Offline safety/contract tests; importing the runner performs no I/O."""
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

PATH = Path(__file__).with_name("run_rev005_audit_reconciliation.py")
spec = importlib.util.spec_from_file_location("audit_reconciliation", PATH)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.created = datetime(2026, 12, 22, tzinfo=timezone.utc)
        self.supplier = {"id": runner.SUPPLIER, "supplier_code": "SUP-000001",
                         "status": "active", "version": 1, "warnings": []}
        self.category = {"id": runner.CATEGORY, "name": f"Synthetic Hardware {runner.MARKER}",
                         "status": "active", "version": 1,
                         "created_at": self.created.isoformat(), "updated_at": self.created.isoformat()}

    def rows(self):
        return [(op, runner.KEYS[op], runner.ACTOR, sorted(runner.expected_fingerprints(op))[0], result, self.created)
                for op, result in [("supplier_create", self.supplier),
                                   ("supplier_category_create", self.category)]]

    def test_original_results_pass(self):
        lines = []
        runner.verify_results(self.rows(), self.created, lines)
        self.assertTrue(lines and all(line.startswith("PASS:") for line in lines))

    def test_wrong_current_versions_fail(self):
        for result in [self.supplier, self.category]:
            with self.subTest(result=result["id"]):
                result["version"] = 4
                with self.assertRaises(runner.ReconciliationFailure):
                    runner.verify_results(self.rows(), self.created, [])
                result["version"] = 1

    def test_incomplete_or_wrong_actor_or_key_fail(self):
        for index, value in [(1, "wrong"), (2, "wrong"), (3, "bad"), (4, None)]:
            with self.subTest(index=index):
                rows = self.rows()
                changed = list(rows[0])
                changed[index] = value
                rows[0] = tuple(changed)
                with self.assertRaises(runner.ReconciliationFailure):
                    runner.verify_results(rows, self.created, [])

    def test_missing_or_duplicate_requests_fail(self):
        for rows in [self.rows()[:1], [self.rows()[0]] * 2]:
            with self.assertRaises(runner.ReconciliationFailure):
                runner.verify_results(rows, self.created, [])

    def test_timestamp_and_extra_data_fail(self):
        self.category["updated_at"] = "2026-12-23T00:00:00Z"
        with self.assertRaises(runner.ReconciliationFailure):
            runner.verify_results(self.rows(), self.created, [])
        self.category["updated_at"] = self.created.isoformat()
        self.supplier["unexpected_sensitive_value"] = "synthetic"
        with self.assertRaises(runner.ReconciliationFailure):
            runner.verify_results(self.rows(), self.created, [])

    def test_noninteractive_execution_never_connects_and_reports_failure(self):
        with patch.object(runner, "source_identity"), patch.object(runner.sys.stdin, "isatty", return_value=False), \
                patch.object(runner.psycopg, "connect") as connect, \
                patch.object(runner, "write_report") as output, patch("builtins.print"):
            self.assertEqual(runner.main(), 1)
            connect.assert_not_called()
            report = output.call_args.args[1]
            self.assertIn("FINAL RESULT: FAIL", report)
            self.assertIn("Process exit status: 1", report)

    def test_wrong_identity_stops_before_fixture_queries(self):
        class Connection:
            def __init__(self):
                self.calls = []

            def execute(self, query):
                self.calls.append(query)
                return self

            def fetchone(self):
                return ("production", runner.ROLE, runner.ROLE, "127.0.0.1", 55433,
                        170000, "on", "repeatable read", False, False, False, False, False)

        conn = Connection()
        with self.assertRaises(runner.ReconciliationFailure):
            runner.reconcile(conn, [])
        self.assertEqual(len(conn.calls), 1)

    def test_fingerprint_fixture_matches_current_schema(self):
        import hashlib
        import hmac
        import json
        from app.schemas.supplier import SupplierCreate, SupplierCategoryCreate
        payloads = {
            "supplier_create": SupplierCreate(name=f"Synthetic Supplier {runner.MARKER}",
                category_id=runner.CATEGORY, phone="03001234567", email="synthetic@example.com",
                cnic="0012345678901", ntn="0012345", strn="0098765", address="Synthetic private address"),
            "supplier_category_create": SupplierCategoryCreate(name=f"Synthetic Hardware {runner.MARKER}"),
        }
        for operation, payload in payloads.items():
            canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True,
                                   separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
            self.assertEqual(runner.expected_fingerprints(operation), {
                hashlib.sha256(canonical).hexdigest(),
                hmac.new(bytes.fromhex("66" * 32), canonical, hashlib.sha256).hexdigest(),
            })


if __name__ == "__main__":
    unittest.main()
