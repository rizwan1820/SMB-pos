import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.user import EmployeeInvite
from app.services import invitation_service


class InvitationBoundaryTests(unittest.TestCase):
    def test_unconfigured_admin_key_and_redirect_fail_before_reservation(self):
        payload = EmployeeInvite(first_name="Test", last_name="Employee",
                                 email="employee@example.com", role_id=uuid4())
        with patch.dict("os.environ", {"SUPABASE_ADMIN_KEY": "", "INVITE_REDIRECT_URL": ""}), \
             patch.object(invitation_service, "tenant_session") as database:
            with self.assertRaises(HTTPException) as raised:
                invitation_service.invite_employee(payload, object())
            self.assertEqual(raised.exception.status_code, 503)
            database.assert_not_called()

    def test_invitation_redirect_rejects_untrusted_origin(self):
        with patch.dict("os.environ", {"SUPABASE_ADMIN_KEY": "synthetic-only",
                                       "FRONTEND_URL": "http://localhost:3000",
                                       "INVITE_REDIRECT_URL": "https://other.invalid/accept-invite"}), \
             patch.object(invitation_service, "tenant_session") as database:
            with self.assertRaises(HTTPException) as raised:
                invitation_service.invite_employee(EmployeeInvite(
                    first_name="Test", last_name="Employee",
                    email="employee@example.com", role_id=uuid4()), object())
            self.assertEqual(raised.exception.status_code, 503)
            database.assert_not_called()

    def test_invitation_routes_require_auth_or_valid_provider_proof(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/users/seats").status_code, 401)
            self.assertEqual(client.post("/users/invitations", json={}).status_code, 401)
            self.assertEqual(client.post("/users/invitations/complete", json={}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
