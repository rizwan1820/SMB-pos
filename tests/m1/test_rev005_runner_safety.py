"""Offline tests: import corrected definitions only; never invoke runner main."""
import ast
import builtins
import getpass
from pathlib import Path
import tempfile
import unittest
import warnings
from contextlib import ExitStack
from unittest.mock import patch

import psycopg  # noqa: F401
import sqlalchemy  # noqa: F401
from tests.m1 import rev005_runner_safety as safety


class RunnerSafetyTests(unittest.TestCase):
    def test_all_runner_imports_have_no_operational_side_effects(self):
        paths = sorted(Path(__file__).parent.glob("run_rev005_*.py"))
        paths += [Path(__file__).with_name(name) for name in (
            "run_local_supplier_reactivation_concurrency.py",
            "run_supabase_supplier_reactivation_concurrency.py",
            "run_supabase_supplier_benchmark.py",
        )]
        # Compile before installing read/write sentinels; execute as an import,
        # never __main__. A SystemExit is a failure, including exit zero.
        sources = [(p, compile(p.read_text(encoding="utf-8-sig"), str(p), "exec")) for p in paths]
        original_open = builtins.open

        def read_only_open(file, mode="r", *args, **kwargs):
            if any(flag in mode for flag in "wax+"):
                raise AssertionError("Import attempted a file write")
            return original_open(file, mode, *args, **kwargs)

        for path, code in sources:
            with self.subTest(runner=path.name), ExitStack() as stack:
                for target in ("builtins.input", "getpass.getpass", "psycopg.connect",
                               "sqlalchemy.create_engine", "socket.create_connection",
                               "subprocess.run", "subprocess.Popen", "sys.exit",
                               "pathlib.Path.write_text", "pathlib.Path.write_bytes"):
                    stack.enter_context(patch(target, side_effect=AssertionError("Import side effect: " + target)))
                stack.enter_context(patch("builtins.open", side_effect=read_only_open))
                stack.enter_context(patch("io.open", side_effect=read_only_open))
                namespace = {"__name__": "offline_import_probe", "__file__": str(path.resolve())}
                try:
                    exec(code, namespace)
                except SystemExit as error:
                    self.fail(f"{path.name} exited during import: {error.code}")
                self.assertTrue(callable(namespace.get("main")), path.name)

    def test_noninteractive_credentials_fail_before_prompt(self):
        with patch.object(safety.sys.stdin, "isatty", return_value=False), patch.object(getpass, "getpass") as prompt:
            with self.assertRaises(RuntimeError):
                safety.secure_password("Synthetic password: ")
            prompt.assert_not_called()

    def test_insecure_getpass_fallback_fails_closed(self):
        def fallback(_):
            warnings.warn("Cannot control echo", getpass.GetPassWarning)
            return "synthetic"
        with patch.object(safety.sys.stdin, "isatty", return_value=True), patch.object(getpass, "getpass", side_effect=fallback):
            with self.assertRaises(getpass.GetPassWarning):
                safety.secure_password("Synthetic password: ")

    def test_empty_credentials_rejected(self):
        with patch.object(safety.sys.stdin, "isatty", return_value=True), patch.object(getpass, "getpass", return_value=""):
            with self.assertRaises(RuntimeError):
                safety.secure_password("Synthetic password: ")

    def test_reports_never_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / "report.txt"
            original.write_text("historical")
            with self.assertRaises(FileExistsError):
                safety.write_report(original, "replacement")
            self.assertEqual(original.read_text(), "historical")
            first, second = safety.new_report_path(original), safety.new_report_path(original)
            self.assertNotEqual(first, second)
            safety.write_report(first, "new result")
            self.assertEqual(first.read_text(), "new result")

    def test_errors_do_not_expose_driver_content(self):
        self.assertEqual(safety.safe_error(RuntimeError("synthetic secret / SQL parameters")), "RuntimeError")

    def test_cli_preflight_failures_are_sanitized(self):
        with patch("builtins.print") as output:
            def fail():
                raise RuntimeError("synthetic credentials and SQL")
            self.assertEqual(safety.run_cli(fail), 1)
            output.assert_called_once_with("Verification failed: RuntimeError")
        self.assertEqual(safety.run_cli(lambda: 0), 0)

    def test_schema_verification_has_no_source_exec(self):
        tree = ast.parse(Path(__file__).with_name("run_rev005_schema_equivalence.py").read_text())
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                             and n.func.id in {"exec", "eval", "compile"} for n in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
