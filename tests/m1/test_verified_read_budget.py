"""Offline counts for the real HTTP dependency chain; SQLite does not enforce RLS."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import dependencies, session_revocation
from app.main import app
from app.models.app_session import AppSession
from app.models.business import Business
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.profile import Profile
from app.models.refund import Refund
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.role import Role
from tests.m1.test_auth_boundaries import synthetic_token


class VerifiedReadBudgetTests(unittest.TestCase):
    def test_session_registration_and_authenticated_reads(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        @event.listens_for(engine, "connect")
        def sqlite_functions(conn, _):
            conn.create_function("set_config", 3, lambda _, value, local: value)
            conn.create_function("now", 0, lambda: "2026-01-01")
            conn.execute("ATTACH ':memory:' AS public")
            conn.execute("CREATE TABLE public.revoked_access_tokens(token_hash TEXT, expires_at TEXT)")
        for model in (Business, Role, Permission, RolePermission, Profile, AppSession, Product, InventoryMovement, Order, OrderItem, Refund):
            model.__table__.create(engine)
        factory = sessionmaker(engine)
        user = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1")
        business = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2")
        role = UUID("cccccccc-cccc-4ccc-8ccc-ccccccccccc3")
        token = synthetic_token(str(UUID("dddddddd-dddd-4ddd-8ddd-ddddddddddd4")))
        with factory.begin() as db:
            permission = UUID("ffffffff-ffff-4fff-8fff-fffffffffff5")
            db.add_all([Permission(id=permission, name="users.read"), RolePermission(business_id=business, role_id=role, permission_id=permission)])
            dashboard_permission = UUID("ffffffff-ffff-4fff-8fff-fffffffffff6")
            db.add_all([Permission(id=dashboard_permission, name="report.dashboard"),
                        RolePermission(business_id=business, role_id=role, permission_id=dashboard_permission)])
            db.add_all([Business(id=business, name="Test"), Role(id=role, business_id=business, name="Test"),
                        Profile(id=user, business_id=business, role_id=role, name="Test", status="active")])
        checkouts, releases, sql = [], [], []
        event.listen(engine, "checkout", lambda *args: checkouts.append(1))
        event.listen(engine, "checkin", lambda *args: releases.append(1))
        event.listen(engine, "before_cursor_execute", lambda *args: sql.append(args[2]))
        with factory() as db:
            session_revocation.register_app_session(db, token, SimpleNamespace(id=user, business_id=business, role_id=role))
        self.assertEqual(len(sql), 1)
        def verify(token):
            self.assertEqual(len(checkouts), len(releases))
            return SimpleNamespace(user=SimpleNamespace(id=user))
        with patch.object(dependencies, "SessionLocal", factory), patch.object(session_revocation, "SessionLocal", factory), \
             patch.object(dependencies, "new_auth_client") as provider, TestClient(app) as client:
            provider.return_value.auth.get_user.side_effect = verify
            replies = {}
            for path, budget in [("/me", 4), ("/me?include_permissions=true", 5), ("/workspace/bootstrap", 6), ("/workspace/bootstrap?include_permissions=true", 7), ("/reports/dashboard", 6), ("/users", 6), ("/users?include_permissions=true", 7), ("/me/permissions", 5)]:
                checkouts.clear()
                releases.clear()
                sql.clear()
                response = client.get(path, headers={"Authorization": "Bearer " + token})
                self.assertEqual(response.status_code, 200, response.text)
                replies[path] = response.json()
                if "include_permissions" in path:
                    self.assertEqual(response.json()["permissions"], ["report.dashboard", "users.read"])
                    if path.startswith("/users"):
                        self.assertEqual(len(response.json()["users"]), 1)
                if not path.startswith("/users"):
                    self.assertIn("no-store", response.headers["cache-control"])
                self.assertEqual((len(checkouts), len(releases), len(sql)), (2, 2, budget))
            self.assertEqual(replies["/workspace/bootstrap"],
                             {"actor": replies["/me"], "dashboard": replies["/reports/dashboard"], "dashboard_allowed": True})
            self.assertEqual(replies["/me?include_permissions=true"], {**replies["/me"], **replies["/me/permissions"]})
            self.assertEqual(replies["/workspace/bootstrap?include_permissions=true"], {**replies["/workspace/bootstrap"], **replies["/me/permissions"]})
            self.assertEqual(client.get("/roles", headers={"Authorization": "Bearer " + token}).status_code, 403)
            with factory.begin() as db:
                db.get(Profile, user).is_platform_admin = True
            self.assertEqual(client.get("/reports/dashboard", headers={"Authorization": "Bearer " + token}).status_code, 403)
            platform = client.get("/workspace/bootstrap", headers={"Authorization": "Bearer " + token})
            self.assertEqual(platform.status_code, 200)
            self.assertIsNone(platform.json()["dashboard"])
            self.assertTrue(platform.json()["actor"]["is_platform_admin"])
            self.assertIn("no-store", platform.headers["cache-control"])
            for path in ("/me?include_permissions=true", "/workspace/bootstrap?include_permissions=true"):
                self.assertEqual(client.get(path, headers={"Authorization": "Bearer " + token}).json()["permissions"], [])

            with factory.begin() as db:
                db.get(Profile, user).session_epoch += 1
            self.assertEqual(client.get("/workspace/bootstrap", headers={"Authorization": "Bearer " + token}).status_code, 401)
            for path in ("/me?include_permissions=true", "/workspace/bootstrap?include_permissions=true"):
                self.assertEqual(client.get(path, headers={"Authorization": "Bearer " + token}).status_code, 401)
            with patch.object(dependencies, "is_revoked", return_value=True):
                provider.reset_mock()
                self.assertEqual(client.get("/workspace/bootstrap", headers={"Authorization": "Bearer " + token}).status_code, 401)
                provider.assert_not_called()
