"""Real SQLite grant mutations; PostgreSQL locks/RLS require later approval."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth.admin_policy import ADMIN_PERMISSIONS, role_grants
from app.database.base import Base
from app.models.business import Business
from app.models.permission import Permission
from app.models.profile import Profile
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.services import role_service


class DashboardRoleGrantTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.factory = sessionmaker(engine)
        self.business, self.other_business = uuid4(), uuid4()
        self.owner_role, self.manager_role, self.custom_role, self.foreign_role = [uuid4() for _ in range(4)]
        self.owner, self.manager = [SimpleNamespace(id=uuid4(), business_id=self.business, role_id=role,
                                                   is_platform_admin=False)
                                    for role in (self.owner_role, self.manager_role)]
        self.employee = uuid4()
        with self.factory.begin() as db:
            db.add_all([Business(id=self.business, name="Synthetic"), Business(id=self.other_business, name="Other")])
            for role, business, name, owner in ((self.owner_role, self.business, "Owner", True),
                    (self.manager_role, self.business, "Manager", False),
                    (self.custom_role, self.business, "Custom", False),
                    (self.foreign_role, self.other_business, "Foreign", False)):
                db.add(Role(id=role, business_id=business, name=name, is_owner=owner))
            for actor in (self.owner, self.manager):
                db.add(Profile(id=actor.id, business_id=self.business, role_id=actor.role_id, name="Synthetic"))
            db.add(Profile(id=self.employee, business_id=self.business, role_id=self.custom_role, name="Employee"))
            for name in ADMIN_PERMISSIONS:
                permission = uuid4()
                db.add(Permission(id=permission, name=name))
                for role in (self.owner_role, self.manager_role):
                    db.add(RolePermission(business_id=self.business, role_id=role, permission_id=permission))
        self.enterContext(patch.object(role_service, "tenant_session", lambda _: self.factory()))
        self.audit = self.enterContext(patch.object(role_service, "audit_admin"))

    def update(self, actor, before, after, role=None):
        return role_service.update_role(role or self.custom_role,
            SimpleNamespace(name="Custom", expected_name="Custom", expected_permission_names=before,
                            permission_names=after), actor)

    def test_owner_grants_revokes_with_audit_and_session_invalidation(self):
        with self.factory() as db:
            initial_epoch = db.get(Profile, self.employee).session_epoch
        result = self.update(self.owner, [], ["report.dashboard"])
        self.assertEqual(result["permission_names"], ["report.dashboard"])
        with self.factory() as db:
            first_epoch = db.get(Profile, self.employee).session_epoch
            self.assertEqual(first_epoch, initial_epoch + 1)
            self.assertEqual(role_grants(db, self.business, self.custom_role), {"report.dashboard"})
        self.update(self.owner, ["report.dashboard"], [])
        with self.factory() as db:
            self.assertEqual(db.get(Profile, self.employee).session_epoch, first_epoch + 1)
            self.assertEqual(role_grants(db, self.business, self.custom_role), set())
        self.assertEqual(self.audit.call_count, 2)
        self.assertEqual(self.audit.call_args.args[1:4], (self.owner, "role.updated", self.custom_role))

    def test_only_owner_can_create_or_change_dashboard_grants(self):
        payload = SimpleNamespace(name="New custom", permission_names=["report.dashboard"])
        with self.assertRaises(HTTPException) as denied:
            role_service.create_role(payload, self.manager)
        self.assertEqual(denied.exception.status_code, 403)
        created = role_service.create_role(payload, self.owner)
        self.assertFalse(created["is_owner"])
        self.assertEqual(created["permission_names"], ["report.dashboard"])
        with self.assertRaises(HTTPException):
            self.update(self.manager, [], ["report.dashboard"])
        self.update(self.owner, [], ["report.dashboard"])
        with self.assertRaises(HTTPException):
            self.update(self.manager, ["report.dashboard"], [])
        self.update(self.manager, ["report.dashboard"], ["report.dashboard"])
        with self.factory() as db:
            self.assertNotIn("report.dashboard", role_service.get_admin_permissions_in_transaction(db, self.manager)["grantable"])
            self.assertIn("report.dashboard", role_service.get_admin_permissions_in_transaction(db, self.owner)["grantable"])

    def test_stale_and_foreign_updates_fail_without_changing_grants(self):
        self.update(self.owner, [], ["report.dashboard"])
        for role, before, status in ((self.custom_role, [], 409), (self.foreign_role, [], 404),
                                    (self.owner_role, [], 403)):
            with self.assertRaises(HTTPException) as error:
                self.update(self.owner, before, [], role)
            self.assertEqual(error.exception.status_code, status)
        with self.factory() as db:
            self.assertEqual(role_grants(db, self.business, self.custom_role), {"report.dashboard"})


if __name__ == "__main__":
    unittest.main()
