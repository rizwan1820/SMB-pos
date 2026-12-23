import base64
import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import dependencies, session_revocation
from app.main import app


def synthetic_token(session_id: str | None = None, expired: bool = False) -> str:
    offset = timedelta(minutes=-10 if expired else 10)
    payload = {"exp": int((datetime.now(timezone.utc) + offset).timestamp())}
    if session_id:
        payload["session_id"] = session_id
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{encoded}.signature"


class AuthBoundaryTests(unittest.TestCase):
    def test_platform_actor_is_denied_on_tenant_route_and_tenant_on_platform_route(self):
        with TestClient(app) as client:
            try:
                app.dependency_overrides[dependencies.get_authenticated_actor] = lambda: SimpleNamespace(
                    id=uuid4(), is_platform_admin=True)
                with patch.object(dependencies, "authenticated_read") as verified:
                    verified.return_value.__enter__.return_value = (SimpleNamespace(is_platform_admin=True), Mock())
                    self.assertEqual(client.get("/users", headers={"Authorization": "Bearer synthetic"}).status_code, 403)
                app.dependency_overrides[dependencies.get_authenticated_actor] = lambda: SimpleNamespace(
                    id=uuid4(), is_platform_admin=False)
                self.assertEqual(client.get("/businesses").status_code, 403)
                self.assertEqual(client.post("/users", json={
                    "name": "Synthetic", "email": "synthetic@example.com", "password": "test-only-password",
                    "role_id": str(uuid4()),
                }).status_code, 403)
            finally:
                app.dependency_overrides.clear()

    def test_revoked_token_is_denied_before_provider_lookup(self):
        with patch.object(dependencies, "is_revoked", return_value=True), \
             patch.object(dependencies, "new_auth_client") as provider:
            with self.assertRaises(HTTPException) as raised:
                dependencies.get_authenticated_actor("retained-token")
            self.assertEqual(raised.exception.status_code, 401)
            provider.assert_not_called()

    def test_verified_provider_identity_resolves_actor(self):
        identity = uuid4()
        session_id = uuid4()
        token = synthetic_token(str(session_id))
        actor = SimpleNamespace(id=identity, business_id=uuid4(), is_platform_admin=False)
        db = Mock()
        with patch.object(dependencies, "is_revoked", return_value=False), \
             patch.object(dependencies, "new_auth_client") as provider, \
             patch.object(dependencies, "SessionLocal", return_value=db), \
             patch.object(dependencies, "resolve_actor", return_value=actor) as resolve:
            provider.return_value.auth.get_user.return_value.user.id = identity
            self.assertIs(dependencies.get_authenticated_actor(token), actor)
            provider.return_value.auth.get_user.assert_called_once_with(token)
            resolve.assert_called_once_with(db, identity, session_id=session_id)
            db.close.assert_called_once()

    def test_unexpected_provider_failure_denies_identity_without_database_actor_lookup(self):
        with patch.object(dependencies, "is_revoked", return_value=False), \
             patch.object(dependencies, "new_auth_client") as provider, \
             patch.object(dependencies, "SessionLocal") as database:
            provider.return_value.auth.get_user.side_effect = RuntimeError("synthetic provider failure")
            with self.assertRaises(HTTPException) as raised:
                dependencies.get_authenticated_actor("invalid-or-expired-token")
            self.assertEqual(raised.exception.status_code, 500)
            database.assert_not_called()

    def test_provider_logout_failure_does_not_record_or_claim_revocation(self):
        auth = Mock()
        auth.get_user.return_value.user.id = uuid4()
        auth.admin.sign_out.side_effect = RuntimeError("synthetic provider failure")
        with patch.object(session_revocation, "is_revoked", return_value=False), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            with self.assertRaises(HTTPException) as raised:
                session_revocation.revoke_request_session(synthetic_token(), "synthetic-refresh")
            self.assertEqual(raised.exception.status_code, 503)
            record.assert_not_called()

    def test_platform_actor_denied_tenant_dependency(self):
        admin = SimpleNamespace(is_platform_admin=True)
        with self.assertRaises(HTTPException) as raised:
            dependencies.get_current_user(admin)
        self.assertEqual(raised.exception.status_code, 403)

    def test_platform_authorization_records_access(self):
        actor = SimpleNamespace(id=uuid4(), is_platform_admin=True)
        request = Mock()
        with patch.object(dependencies, "record_platform_access") as audit:
            self.assertIs(dependencies.require_platform_admin(request, actor), actor)
            audit.assert_called_once_with(actor.id, request)
        with self.assertRaises(HTTPException):
            dependencies.require_platform_admin(request, SimpleNamespace(is_platform_admin=False))

    def test_logout_revokes_only_supplied_session_then_records_hash(self):
        token = synthetic_token()
        user_id = uuid4()
        auth = Mock()
        auth.get_user.return_value.user.id = user_id
        with patch.object(session_revocation, "is_revoked", return_value=False), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            session_revocation.revoke_request_session(token, "other-user-refresh")
            auth.admin.sign_out.assert_called_once_with(token, "local")
            auth.refresh_session.assert_not_called()
            record.assert_called_once_with(token, user_id)

    def test_refresh_replay_failure_does_not_claim_logout(self):
        auth = Mock()
        auth.get_user.side_effect = RuntimeError("expired")
        auth.refresh_session.side_effect = RuntimeError("invalid refresh")
        with patch.object(session_revocation, "is_revoked", return_value=False), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            with self.assertRaises(HTTPException) as raised:
                session_revocation.revoke_request_session("expired-token", "replayed-refresh")
            self.assertEqual(raised.exception.status_code, 401)
            auth.admin.sign_out.assert_not_called()
            record.assert_not_called()

    def test_expired_access_cookie_can_logout_using_refresh_session(self):
        renewed_token = synthetic_token()
        actor_id = uuid4()
        auth = Mock()
        auth.refresh_session.return_value.user.id = actor_id
        auth.refresh_session.return_value.session.access_token = renewed_token
        with patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            session_revocation.revoke_request_session(None, "retained-refresh")
            auth.get_user.assert_not_called()
            auth.refresh_session.assert_called_once_with("retained-refresh")
            auth.admin.sign_out.assert_called_once_with(renewed_token, "local")
            record.assert_called_once_with(renewed_token, actor_id)

    def test_expired_cookie_refresh_must_keep_the_same_session(self):
        old_token = synthetic_token("session-a", expired=True)
        renewed_token = synthetic_token("session-a")
        auth = Mock()
        auth.get_user.side_effect = RuntimeError("expired")
        auth.refresh_session.return_value.user.id = uuid4()
        auth.refresh_session.return_value.session.access_token = renewed_token
        with patch.object(session_revocation, "is_revoked", return_value=False), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            session_revocation.revoke_request_session(old_token, "same-session-refresh")
            auth.admin.sign_out.assert_called_once_with(renewed_token, "local")
            record.assert_called_once()
            auth.admin.sign_out.reset_mock()
            record.reset_mock()
            auth.refresh_session.return_value.session.access_token = synthetic_token("session-b")
            with self.assertRaises(HTTPException) as raised:
                session_revocation.revoke_request_session(old_token, "other-session-refresh")
            self.assertEqual(raised.exception.status_code, 401)
            auth.admin.sign_out.assert_not_called()
            record.assert_not_called()

    def test_revoked_access_cookie_cannot_claim_logout_with_live_refresh(self):
        old_token = synthetic_token("session-a", expired=True)
        new_token = synthetic_token("session-a")
        auth = Mock()
        auth.refresh_session.return_value.user.id = uuid4()
        auth.refresh_session.return_value.session.access_token = new_token
        with patch.object(session_revocation, "is_revoked", return_value=True), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            session_revocation.revoke_request_session(old_token, "live-refresh")
            auth.get_user.assert_not_called()
            auth.refresh_session.assert_called_once_with("live-refresh")
            auth.admin.sign_out.assert_called_once_with(new_token, "local")
            record.assert_called_once_with(new_token, auth.refresh_session.return_value.user.id)

    def test_revoked_access_cookie_rejects_mismatched_refresh(self):
        old_token = synthetic_token("session-a", expired=True)
        auth = Mock()
        auth.refresh_session.return_value.user.id = uuid4()
        auth.refresh_session.return_value.session.access_token = synthetic_token("session-b")
        with patch.object(session_revocation, "is_revoked", return_value=True), \
             patch.object(session_revocation, "new_auth_client") as provider, \
             patch.object(session_revocation, "record_revocation") as record:
            provider.return_value.auth = auth
            with self.assertRaises(HTTPException) as raised:
                session_revocation.revoke_request_session(old_token, "other-session-refresh")
            self.assertEqual(raised.exception.status_code, 401)
            auth.admin.sign_out.assert_not_called()
            record.assert_not_called()


if __name__ == "__main__":
    unittest.main()
