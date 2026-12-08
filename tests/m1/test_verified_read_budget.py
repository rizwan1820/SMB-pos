"""Offline counts for the real HTTP dependency chain; SQLite does not enforce RLS."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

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
        user, business, role = uuid4(), uuid4(), uuid4()
        token = synthetic_token(str(uuid4()))
        with factory.begin() as db:
            permission = uuid4()
            db.add_all([Permission(id=permission, name="users.read"), RolePermission(business_id=business, role_id=role, permission_id=permission)])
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
            for path, budget in [("/me", 4), ("/reports/dashboard", 5), ("/users", 6), ("/me/permissions", 5)]:
                checkouts.clear()
                releases.clear()
                sql.clear()
                response = client.get(path, headers={"Authorization": "Bearer " + token})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual((len(checkouts), len(releases), len(sql)), (2, 2, budget))
            self.assertEqual(client.get("/roles", headers={"Authorization": "Bearer " + token}).status_code, 403)
            with factory.begin() as db:
                db.get(Profile, user).is_platform_admin = True
            self.assertEqual(client.get("/reports/dashboard", headers={"Authorization": "Bearer " + token}).status_code, 403)
