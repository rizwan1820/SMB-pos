"""Inspect engine construction with mocked factories; never connect."""
import os
import runpy
from unittest import TestCase
from unittest.mock import patch


class LoginConnectionSettingsTests(TestCase):
    def verify(self, local):
        environment = {"LOCAL_BENCHMARK_MODE": "1" if local else "0",
                       "DATABASE_URL": "postgresql://synthetic:synthetic@localhost/test",
                       "LOCAL_BENCHMARK_RUNTIME_URL": "postgresql://synthetic:synthetic@localhost/test"}
        with patch.dict(os.environ, environment), patch("dotenv.load_dotenv"), patch("sqlalchemy.create_engine") as create, patch("app.database.local_benchmark_guard.verify_local_connection") as guard:
            runpy.run_path("app/database/connection.py")
        options = create.call_args.kwargs
        self.assertEqual(options["connect_args"], {"sslmode": "disable" if local else "require", "connect_timeout": 8})
        self.assertEqual(options["pool_recycle"], 300)
        self.assertEqual(options["pool_timeout"], 10)
        self.assertTrue(options["pool_pre_ping"])
        self.assertTrue(options["hide_parameters"])
        self.assertFalse(options["echo"])
        self.assertEqual(guard.call_count, int(local))

    def test_normal_tls_settings(self):
        self.verify(False)

    def test_local_benchmark_preserves_guard_and_ssl(self):
        self.verify(True)
