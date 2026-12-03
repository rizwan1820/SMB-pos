"""Pending management policies must not expose ordinary runtime mutations."""

import unittest
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException

from app.routes.businesses import create_business, get_business, get_business_users, get_businesses, update_business_settings, update_business_status
from app.routes.roles import create_role
from app.services import business_service, role_service, user_service
from app.auth.actor import Actor
from app.database.tenant_context import tenant_session


class ManagementFailClosedTests(unittest.TestCase):
    def test_business_settings_update_denied_until_named_permission(self):
        with self.assertRaises(HTTPException) as raised:
            update_business_settings(settings=object(), current_user=object())
        self.assertEqual(raised.exception.status_code, 403)

    def test_role_creation_denied_until_role_management_policy(self):
        with self.assertRaises(HTTPException) as raised:
            create_role(role=object(), current_user=object())
        self.assertEqual(raised.exception.status_code, 403)

    def test_platform_business_paths_denied_until_support_policy(self):
        calls = (
            lambda: get_businesses(current_user=object()),
            lambda: create_business(business=object(), current_user=object()),
            lambda: get_business(business_id=object(), current_user=object()),
            lambda: get_business_users(business_id=object(), current_user=object()),
            lambda: update_business_status(business_id=object(), status_update=object(), current_user=object()),
        )
        for call in calls:
            with self.assertRaises(HTTPException) as raised:
                call()
            self.assertEqual(raised.exception.status_code, 403)

    def test_direct_service_calls_fail_before_external_or_database_effects(self):
        calls = (
            lambda: user_service.create_user(object(), object()),
            lambda: role_service.create_role(object(), uuid4()),
            lambda: business_service.create_business(object()),
            lambda: business_service.get_businesses(),
            lambda: business_service.update_business_settings(object(), object()),
        )
        for call in calls:
            with self.assertRaises(HTTPException) as raised:
                call()
            self.assertEqual(raised.exception.status_code, 403)

    def test_platform_actor_cannot_open_tenant_session(self):
        actor = Actor(uuid4(), "Synthetic", uuid4(), uuid4(), "active", True,
                      datetime.now(timezone.utc))
        with self.assertRaises(PermissionError):
            tenant_session(actor, session_factory=lambda: None)


if __name__ == "__main__":
    unittest.main()
