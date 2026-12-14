"""Offline configuration checks: synthetic keys, no provider or database calls."""
import base64
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from app.database import local_benchmark_guard as guard


def legacy_key(role="anon", ref="xpxgiwexmvjwgqamadnq", alg="HS256"):
    def part(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
    return ".".join((part({"alg": alg, "typ": "JWT"}),
                     part({"role": role, "ref": ref}), part("synthetic-signature")))


class LocalBenchmarkAuthTests(unittest.TestCase):
    def configuration(self, **overrides):
        return {"LOCAL_BENCHMARK_MODE": "1",
                "SUPABASE_URL": "https://xpxgiwexmvjwgqamadnq.supabase.co",
                "SUPABASE_KEY": legacy_key(), **overrides}

    def initialize(self):
        return runpy.run_path(str(Path(__file__).resolve().parents[2] / "app/auth/supabase_auth.py"))

    def test_public_key_types_initialize_without_dotenv_or_network(self):
        for key in (legacy_key(), "sb_publishable_synthetic-public-key"):
            with self.subTest(key_type=key.split("_")[0]), \
                 patch.dict(os.environ, self.configuration(SUPABASE_KEY=key), clear=True), \
                 patch("dotenv.load_dotenv") as dotenv, \
                 patch("supabase.create_client") as client, \
                 patch("httpx.HTTPTransport"), patch("atexit.register"), \
                 patch("psycopg.connect", side_effect=AssertionError("Database prohibited")), \
                 patch("socket.create_connection", side_effect=AssertionError("Network prohibited")):
                self.initialize()
                client.assert_called_once_with(self.configuration()["SUPABASE_URL"], key)
                dotenv.assert_not_called()

    def test_unsafe_configuration_rejected_before_client_construction(self):
        cases = [
            {"SUPABASE_KEY": value} for value in (
                "", "sb_secret_synthetic-secret", "sb_publishable_", "sb_publishable_bad key",
                "opaque-key", legacy_key("service_role"), legacy_key("authenticated"),
                legacy_key(ref="wrong-project"), legacy_key(alg="none"),
                "e30.e30.signature", legacy_key() + ".extra", "x" * 5000,
            )
        ] + [{"SUPABASE_URL": value} for value in (
            "https://wrong-project.supabase.co", "http://xpxgiwexmvjwgqamadnq.supabase.co",
            "https://xpxgiwexmvjwgqamadnq.supabase.co/", "",
        )] + [{"SUPABASE_ADMIN_KEY": "synthetic-admin"}, {"M0_TEST_MODE": "1"},
              {"M0_RUNNER_TEST_MODE": "1"}]
        for override in cases:
            with self.subTest(fields=list(override)), \
                 patch.dict(os.environ, self.configuration(**override), clear=True), \
                 patch("supabase.create_client") as client, patch("httpx.HTTPTransport") as transport:
                with self.assertRaises(guard.LocalBenchmarkError) as raised:
                    self.initialize()
                self.assertNotIn(os.environ["SUPABASE_KEY"] or "unmatchable", str(raised.exception))
                client.assert_not_called()
                transport.assert_not_called()

    def test_validator_requires_explicit_local_mode(self):
        with patch.dict(os.environ, self.configuration(LOCAL_BENCHMARK_MODE="0"), clear=True):
            with self.assertRaises(guard.LocalBenchmarkError):
                guard.validate_local_auth()

    def test_normal_initialization_keeps_existing_configuration_path(self):
        with patch.dict(os.environ, self.configuration(LOCAL_BENCHMARK_MODE="0", SUPABASE_KEY="ordinary-config"), clear=True), \
             patch("dotenv.load_dotenv") as dotenv, patch("supabase.create_client") as client, \
             patch("httpx.HTTPTransport"), patch("atexit.register"):
            self.initialize()
            dotenv.assert_called_once()
            client.assert_called_once()

    def test_launcher_rejects_unsafe_key_before_database_or_server_start(self):
        from tests.m1 import run_local_benchmark_api as launcher
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(launcher, "getpass", side_effect=["synthetic-password", "sb_secret_synthetic-secret"]), \
             patch.object(launcher, "verify_local_connection") as database, \
             patch.object(launcher.uvicorn, "run") as server:
            with self.assertRaises(guard.LocalBenchmarkError):
                launcher.main()
            database.assert_not_called()
            server.assert_not_called()


if __name__ == "__main__":
    unittest.main()
