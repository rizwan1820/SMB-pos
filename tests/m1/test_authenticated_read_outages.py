"""Mocked authenticated-read preflight only; downstream exceptions stay owned by callers."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4
import httpx
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, TimeoutError
from supabase_auth.errors import AuthApiError, AuthRetryableError, AuthInvalidJwtError, AuthSessionMissingError
from app.auth import dependencies as dep


class AuthenticatedReadOutageTests(TestCase):
    def setUp(self):
        self.db = Mock()
        self.actor = SimpleNamespace(id=uuid4(), business_id=uuid4())
        self.revoked = self.enterContext(patch.object(dep, "is_revoked", return_value=False))
        self.provider = self.enterContext(patch.object(dep, "new_auth_client"))
        self.auth = self.provider.return_value.auth
        self.auth.get_user.return_value.user.id = self.actor.id
        self.factory = self.enterContext(patch.object(dep, "SessionLocal", return_value=self.db))
        self.enterContext(patch.object(dep, "verified_session_id", return_value=uuid4()))
        self.bind = self.enterContext(patch.object(dep, "bind_verified_actor"))
        self.resolve = self.enterContext(patch.object(dep, "resolve_actor", return_value=self.actor))

    def denied(self, status):
        with self.assertRaises(HTTPException) as error:
            with dep.authenticated_read("synthetic-token"):
                self.fail("Unverified actor yielded")
        self.assertEqual(error.exception.status_code, status)
        self.assertNotIn("SENSITIVE", error.exception.detail)

    def test_provider_code_classification(self):
        for error, status in [
            (AuthApiError("SENSITIVE", 401, "bad_jwt"), 401),
            (AuthApiError("SENSITIVE", 400, "session_not_found"), 401),
            (AuthInvalidJwtError("SENSITIVE"), 401),
            (AuthSessionMissingError(), 401),
            (AuthApiError("SENSITIVE", 401, None), 500),
            (AuthApiError("SENSITIVE", 400, "validation_failed"), 500),
            (AuthApiError("SENSITIVE", 403, None), 403),
            (AuthApiError("SENSITIVE", 429, "over_request_rate_limit"), 429),
            (AuthApiError("SENSITIVE", 503, None), 503),
            (AuthRetryableError("SENSITIVE", 503), 503),
            (httpx.ConnectError("SENSITIVE"), 503),
            (RuntimeError("SENSITIVE"), 500),
        ]:
            with self.subTest(status=status, kind=type(error).__name__):
                self.auth.get_user.side_effect = error
                self.denied(status)
        self.factory.assert_not_called()

    def test_revocation_database_outage_not_invalid_session(self):
        self.revoked.side_effect = OperationalError("SENSITIVE_SQL", {}, Exception("SENSITIVE"), connection_invalidated=True)
        self.denied(503)
        self.provider.assert_not_called()

    def test_revoked_session_is_definitive(self):
        self.revoked.return_value = True
        self.denied(401)
        self.provider.assert_not_called()

    def test_actor_disconnect_and_checkout_cleanup(self):
        for failure in (TimeoutError("SENSITIVE"), OperationalError("SENSITIVE", {}, Exception(), connection_invalidated=True)):
            self.db.reset_mock()
            self.resolve.side_effect = failure
            self.denied(503)
            self.db.close.assert_called_once()
            self.db.commit.assert_not_called()

    def test_stale_session_and_account_denials_preserved(self):
        for status in (401, 403):
            self.resolve.side_effect = HTTPException(status, "Account unavailable")
            self.denied(status)

    def test_malformed_success_is_internal_not_invalid_auth(self):
        self.auth.get_user.return_value.user = None
        self.denied(500)
        self.factory.assert_not_called()

    def test_manual_retry_after_provider_outage(self):
        response = self.auth.get_user.return_value
        self.auth.get_user.side_effect = [httpx.ReadTimeout("SENSITIVE"), response]
        self.denied(503)
        with dep.authenticated_read("synthetic-token") as (actor, db):
            self.assertIs(actor, self.actor)
            self.assertIs(db, self.db)
        self.assertEqual(self.auth.get_user.call_count, 2)
        self.db.close.assert_called_once()

    def test_post_yield_errors_are_not_authentication_errors(self):
        for error in (RuntimeError("downstream"), TimeoutError("downstream"), HTTPException(409, "downstream")):
            with self.subTest(kind=type(error).__name__):
                self.db.reset_mock()
                with self.assertRaises(type(error)) as caught:
                    with dep.authenticated_read("synthetic-token"):
                        raise error
                self.assertIs(caught.exception, error)
                self.db.close.assert_called_once()
                self.db.commit.assert_not_called()
                self.db.rollback.assert_not_called()

    def test_failure_logging_is_sanitized(self):
        self.resolve.side_effect = ValueError("SENSITIVE_SQL_PASSWORD_TOKEN")
        with self.assertLogs(dep.__name__) as logs:
            self.denied(500)
        self.assertIn("actor_verification", " ".join(logs.output))
        self.assertNotIn("SENSITIVE", " ".join(logs.output))
