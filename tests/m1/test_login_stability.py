"""Mocked login failures only; no Auth or database network calls."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, TimeoutError
from supabase_auth.errors import AuthApiError, AuthRetryableError, AuthUnknownError

from app.services import user_service as service
from app.routes.users import router


class LoginStabilityTests(TestCase):
    def setUp(self):
        self.user = SimpleNamespace(email="synthetic@example.com", password="SENSITIVE_PASSWORD")
        self.db = Mock()
        self.auth = Mock()
        self.session = SimpleNamespace(access_token="SENSITIVE_TOKEN", refresh_token="SENSITIVE_REFRESH", expires_in=3600)
        self.auth.sign_in_with_password.return_value = SimpleNamespace(user=SimpleNamespace(id=str(uuid4())), session=self.session)
        self.enterContext(patch.object(service, "new_auth_client", return_value=SimpleNamespace(auth=self.auth)))
        self.factory = self.enterContext(patch.object(service, "SessionLocal", return_value=self.db))
        self.bind = self.enterContext(patch.object(service, "bind_verified_actor"))
        self.resolve = self.enterContext(patch.object(service, "resolve_actor", return_value=Mock()))
        self.register = self.enterContext(patch.object(service, "register_app_session"))

    def failure(self, status):
        with self.assertRaises(HTTPException) as error:
            service.login_user(self.user)
        self.assertEqual(error.exception.status_code, status)
        self.assertNotIn("SENSITIVE", error.exception.detail)

    def test_success_closes_private_client_and_session(self):
        self.assertIs(service.login_user(self.user), self.session)
        self.register.assert_called_once()
        self.auth.close.assert_called_once()
        self.db.close.assert_called_once()

    def test_only_confirmed_provider_credentials_are_401(self):
        for code, status in [("invalid_credentials", 401), (None, 500), ("validation_failed", 500), ("email_not_confirmed", 403), ("user_banned", 403)]:
            with self.subTest(code=code):
                self.auth.sign_in_with_password.side_effect = AuthApiError("SENSITIVE_PROVIDER", 400, code)
                self.failure(status)
        self.factory.assert_not_called()

    def test_provider_rate_limit(self):
        self.auth.sign_in_with_password.side_effect = AuthApiError("SENSITIVE", 429, "over_request_rate_limit")
        self.failure(429)

    def test_provider_connectivity(self):
        for error in [httpx.ConnectError("SENSITIVE"), AuthRetryableError("SENSITIVE", 503), AuthUnknownError("SENSITIVE", httpx.ReadTimeout("SENSITIVE"))]:
            with self.subTest(kind=type(error).__name__):
                self.auth.sign_in_with_password.side_effect = error
                self.failure(503)

    def test_account_denial_preserved_and_cleaned_up(self):
        self.resolve.side_effect = HTTPException(403, "Account unavailable")
        self.failure(403)
        self.db.rollback.assert_called_once()
        self.db.close.assert_called_once()
        self.register.assert_not_called()

    def test_checkout_timeout(self):
        self.bind.side_effect = TimeoutError("SENSITIVE_SQL")
        self.failure(503)
        self.db.rollback.assert_called_once()

    def test_disconnect_during_actor_resolution(self):
        self.resolve.side_effect = OperationalError("SENSITIVE_SQL", {"secret": "SENSITIVE"}, Exception("SENSITIVE"), connection_invalidated=True)
        self.failure(503)
        self.db.close.assert_called_once()
        self.register.assert_not_called()

    def test_uncertain_registration_commit_not_replayed_and_no_cookies(self):
        self.db.commit.side_effect = OperationalError("SENSITIVE_SQL", {}, Exception("SENSITIVE"), connection_invalidated=True)
        self.register.side_effect = lambda db, token, actor: db.commit()
        app = FastAPI()
        app.include_router(router)
        with TestClient(app) as client:
            response = client.post("/login", json=vars(self.user))
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("set-cookie", response.headers)
        self.assertNotIn("SENSITIVE", response.text)
        self.db.commit.assert_called_once()
        self.register.assert_called_once()
        self.auth.sign_in_with_password.assert_called_once()
        self.db.rollback.assert_called_once()

    def test_unexpected_registration_failure_sanitized(self):
        self.register.side_effect = ValueError("SENSITIVE")
        self.failure(500)
        self.db.rollback.assert_called_once()

    def test_manual_login_after_transient_failure(self):
        self.auth.sign_in_with_password.side_effect = [httpx.ConnectError("SENSITIVE"), self.auth.sign_in_with_password.return_value]
        self.failure(503)
        self.assertIs(service.login_user(self.user), self.session)
        self.assertEqual(self.auth.sign_in_with_password.call_count, 2)
        self.register.assert_called_once()

    def test_malformed_provider_success_not_invalid_credentials(self):
        self.auth.sign_in_with_password.return_value.session = None
        self.failure(500)

    def test_diagnostics_have_stage_without_exception_details(self):
        self.register.side_effect = ValueError("SENSITIVE_SQL_TOKEN_PASSWORD")
        with self.assertLogs(service.__name__, level="WARNING") as captured:
            self.failure(500)
        self.assertIn("session_registration", " ".join(captured.output))
        self.assertNotIn("SENSITIVE", " ".join(captured.output))

    def test_successful_route_sets_existing_secure_cookie_contract(self):
        app = FastAPI(); app.include_router(router)
        with TestClient(app) as client:
            response = client.post("/login", json=vars(self.user))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.headers.get_list("set-cookie")), 2)
        self.assertTrue(all("HttpOnly" in cookie for cookie in response.headers.get_list("set-cookie")))
