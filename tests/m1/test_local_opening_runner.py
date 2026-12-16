import os
from unittest import TestCase
from unittest.mock import patch

from tests.m1 import run_local_opening_verification as runner


class LocalOpeningRunnerTests(TestCase):
    def test_noninteractive_fails_before_password_or_connection(self):
        with patch.object(runner.sys.stdin, "isatty", return_value=False):
            with self.assertRaises(runner.VerificationStop):
                runner.guard_environment()

    def test_conflicting_modes_and_connection_overrides_fail_closed(self):
        for key, value in (("M0_TEST_MODE", "1"), ("M0_RUNNER_TEST_MODE", "1"),
                           ("DATABASE_URL", "postgresql://unexpected"),
                           ("PGOPTIONS", "unsafe"), ("SUPABASE_ADMIN_KEY", "synthetic")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}, clear=True), \
                    patch.object(runner.sys.stdin, "isatty", return_value=True):
                with self.assertRaises(runner.VerificationStop):
                    runner.guard_environment()

    def test_unconfirmed_entry_point_never_connects(self):
        with patch.object(runner.sys, "argv", ["runner"]), patch.object(runner, "make_engine") as engine:
            with self.assertRaises(runner.VerificationStop):
                runner.main()
            engine.assert_not_called()

    def test_target_is_pinned_and_password_only_in_memory(self):
        with patch.object(runner, "verify_local_connection") as verify, patch.object(runner, "create_engine") as create:
            runner.make_engine(runner.RUNTIME, "synthetic-test-password")
        url = create.call_args.args[0]
        self.assertEqual((url.host, url.port, url.database, url.username),
                         ("127.0.0.1", 55433, "smb_pos_local_benchmark", "smb_pos_m0_runtime"))
        self.assertTrue(create.call_args.kwargs["hide_parameters"])
        self.assertEqual(verify.call_args.args[1], runner.RUNTIME)

    def test_backup_policy_normalization_does_not_drop_restrictions(self):
        left = "(business_id = (NULLIF(current_setting('app.business_id'::text, true), ''::text))::uuid)"
        right = "business_id=NULLIF(current_setting('app.business_id', true), '')::uuid"
        self.assertEqual(runner.normalized_policy(left), runner.normalized_policy(right))
        self.assertNotEqual(runner.normalized_policy(left + " AND false"), runner.normalized_policy(right))
