import unittest
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.auth.actor import Actor, resolve_actor
from app.models.business import Business
from app.models.profile import Profile
from app.models.role import Role


class ActorTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        # SQLite covers membership logic; PostgreSQL context/RLS is covered by
        # the guarded non-owner probes.
        event.listen(self.engine, "connect", lambda connection, _: connection.create_function(
            "set_config", 3, lambda key, value, local: value))
        for model in (Business, Role, Profile):
            model.__table__.create(self.engine)
        self.business_id, self.role_id, self.user_id = uuid4(), uuid4(), uuid4()
        self.profile = Profile(
            id=self.user_id, business_id=self.business_id, role_id=self.role_id,
            status="active", name="Test User", is_platform_admin=False,
            created_at=datetime.now(timezone.utc),
        )
        self.business = Business(id=self.business_id, name="Synthetic business", status="active")
        self.role = Role(id=self.role_id, name="Synthetic role", business_id=self.business_id)

    def tearDown(self):
        self.engine.dispose()

    def resolve(self):
        with Session(self.engine, expire_on_commit=False) as db:
            db.add_all([record for record in (self.business, self.role, self.profile) if record is not None])
            db.commit()
        # A new request must query current DB membership, not an ORM identity cache.
        with Session(self.engine) as db:
            return resolve_actor(db, self.user_id)

    def assert_denied(self):
        with self.assertRaises(HTTPException) as raised:
            self.resolve()
        self.assertEqual(raised.exception.status_code, 403)

    def test_active_membership_returns_detached_actor(self):
        actor = self.resolve()
        self.assertIsInstance(actor, Actor)
        self.assertEqual(actor.business_id, self.business_id)
        with self.assertRaises(AttributeError):
            actor.business_id = uuid4()

    def test_missing_and_inactive_profile_denied(self):
        original = self.profile
        self.profile = None
        self.assert_denied()
        self.profile = original
        self.profile.status = "inactive"
        self.assert_denied()

    def test_wrong_business_role_denied(self):
        self.role.business_id = uuid4()
        self.assert_denied()

    def test_inactive_business_denied(self):
        self.business.status = "inactive"
        self.assert_denied()

    def test_missing_business_or_role_denied(self):
        self.business = None
        self.assert_denied()

    def test_missing_role_denied(self):
        self.role = None
        self.assert_denied()

    def test_platform_actor_retains_existing_inactive_business_exception(self):
        self.profile.is_platform_admin = True
        self.business.status = "inactive"
        self.assertTrue(self.resolve().is_platform_admin)

    def test_membership_bootstrap_reads_profile_before_business_and_role(self):
        selects = []
        def count(conn, cursor, statement, parameters, context, many):
            if statement.lstrip().upper().startswith("SELECT"):
                selects.append(statement)
        event.listen(self.engine, "before_cursor_execute", count)
        self.resolve()
        self.assertEqual(len(selects), 3)
        self.assertIn("FROM profiles", selects[0])
        self.assertIn("set_config('app.business_id'", selects[1])
        self.assertIn("FROM businesses JOIN roles", selects[2])


if __name__ == "__main__":
    unittest.main()
