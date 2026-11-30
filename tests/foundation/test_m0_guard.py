"""Offline checks: unsafe connections must fail before any network access."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.database.m0_test_guard import M0GuardError, check_url, load_test_settings


class M0GuardTests(unittest.TestCase):
    def test_rejects_wrong_targets_and_roles(self):
        examples = [
            "postgresql://smb_pos_m0_migrator:secret@db.other.supabase.co:5432/postgres",
            "postgresql://postgres:secret@db.xpxgiwexmvjwgqamadnq.supabase.co:5432/postgres",
            "postgresql://smb_pos_m0_migrator:secret@db.xpxgiwexmvjwgqamadnq.supabase.co:6543/postgres",
            "postgresql://smb_pos_m0_migrator:secret@db.xpxgiwexmvjwgqamadnq.supabase.co:5432/other",
            "postgresql://smb_pos_m0_migrator:secret@db.xpxgiwexmvjwgqamadnq.supabase.co:5432/postgres?sslmode=disable",
            "postgresql://smb_pos_m0_migrator.xpxgiwexmvjwgqamadnq:CHANGE_ME_MIGRATOR@aws-0-test.pooler.supabase.com:5432/postgres",
        ]
        for url in examples:
            with self.subTest(url=url.split("@")[1]):
                with self.assertRaises(M0GuardError):
                    check_url(url, "smb_pos_m0_migrator")

    def test_accepts_only_pinned_project_shape(self):
        direct = "postgresql://smb_pos_m0_migrator:secret@db.xpxgiwexmvjwgqamadnq.supabase.co:5432/postgres"
        pooled = "postgresql://smb_pos_m0_runtime.xpxgiwexmvjwgqamadnq:secret@aws-0-test.pooler.supabase.com:5432/postgres"
        self.assertEqual(check_url(direct, "smb_pos_m0_migrator"), "direct")
        self.assertEqual(check_url(pooled, "smb_pos_m0_runtime"), "session-pooler")

    def test_requires_explicit_private_confirmation(self):
        with TemporaryDirectory() as directory:
            test_env = Path(directory) / ".env.test"
            test_env.write_text("M0_TEST_PROJECT_REF=xpxgiwexmvjwgqamadnq\nM0_TEST_PROJECT_URL=https://xpxgiwexmvjwgqamadnq.supabase.co\n", encoding="utf-8")
            with patch("app.database.m0_test_guard.TEST_ENV", test_env):
                with self.assertRaises(M0GuardError):
                    load_test_settings()


if __name__ == "__main__":
    unittest.main()
