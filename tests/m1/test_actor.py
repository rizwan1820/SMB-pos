import unittest
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.auth.actor import Actor, resolve_actor
from app.models.app_session import AppSession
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
        for model in (Business, Role, Profile, AppSession):
            model.__table__.create(self.engine)
        self.business_id, self.role_id, self.user_id = uuid4(), uuid4(), uuid4()
        self.profile = Profile(
            id=self.user_id, business_id=self.business_id, role_id=self.role_id,
            status="active", name="Test User", is_platform_admin=False,
            created_at=datetime.now(timezone.utc),
        )
        self.business = Business(id=self.business_id, name="Synthetic business", status="active", currency="PKR")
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
        self.assertEqual(actor.currency, "PKR")
        self.assertEqual(actor.timezone, "Asia/Karachi")
        with self.assertRaises(AttributeError):
            actor.business_id = uuid4()

    def test_currency_is_resolved_from_each_business(self):
        other_business_id = uuid4()
        other_role_id = uuid4()
        other_user_id = uuid4()

        with Session(self.engine) as db:
            db.add_all([
                self.business,
                self.role,
                self.profile,
                Business(
                    id=other_business_id,
                    name="USD business",
                    status="active",
                    currency="USD",
                    timezone="America/New_York",
                ),
                Role(
                    id=other_role_id,
                    name="USD role",
                    business_id=other_business_id,
                ),
                Profile(
                    id=other_user_id,
                    business_id=other_business_id,
                    role_id=other_role_id,
                    status="active",
                    name="USD User",
                    is_platform_admin=False,
                    created_at=datetime.now(timezone.utc),
                ),
            ])
            db.commit()

        for user_id, business_id, currency in (
            (self.user_id, self.business_id, "PKR"),
            (other_user_id, other_business_id, "USD"),
            (self.user_id, self.business_id, "PKR"),
        ):
            with Session(self.engine) as db:
                actor = resolve_actor(db, user_id)
                self.assertEqual(actor.business_id, business_id)
                self.assertEqual(actor.currency, currency)
                expected_timezone = (
                    "Asia/Karachi"
                    if business_id == self.business_id
                    else "America/New_York"
                )
                self.assertEqual(actor.timezone, expected_timezone)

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
        self.assertEqual(len(selects), 2)
        self.assertIn("FROM profiles", selects[0])
        self.assertIn("set_config(", selects[0])
        self.assertIn("CAST(profiles.business_id", selects[0])
        self.assertIn("FROM businesses JOIN roles", selects[1])

    def test_authenticated_resolution_checks_session_epoch_in_business_query(self):
        session_id = uuid4()
        with Session(self.engine) as db:
            db.add_all([self.business, self.role, self.profile])
            db.add(AppSession(session_id=session_id, business_id=self.business_id,
                              profile_id=self.user_id, epoch=1))
            db.commit()
        statements = []
        event.listen(self.engine, "before_cursor_execute",
                     lambda conn, cursor, sql, params, context, many: statements.append(sql))
        with Session(self.engine) as db:
            actor = resolve_actor(db, self.user_id, session_id=session_id)
            self.assertEqual(actor.id, self.user_id)
            self.assertEqual(actor.currency, "PKR")
            self.assertEqual(actor.timezone, "Asia/Karachi")
        self.assertEqual(len([sql for sql in statements if sql.lstrip().upper().startswith("SELECT")]), 2)
        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as missing:
                resolve_actor(db, self.user_id, session_id=uuid4())
            self.assertEqual(missing.exception.status_code, 401)
        with Session(self.engine) as db:
            db.get(Profile, self.user_id).session_epoch = 2
            db.commit()
        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as stale:
                resolve_actor(db, self.user_id, session_id=session_id)
            self.assertEqual(stale.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
