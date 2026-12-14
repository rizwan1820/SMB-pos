"""HTTP contract and connection budgets. Only the Auth provider and PostgreSQL GUCs are simulated."""
from collections import Counter
from contextlib import ExitStack
from math import ceil
from statistics import median
from time import perf_counter
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import dependencies, session_revocation
from app.database import connection
from app.database.base import Base
from app.main import app
from app.models.business import Business
from app.models.category import Category
from app.models.customer import Customer
from app.models.product import Product
from app.models.profile import Profile
from app.models.role import Role
from tests.m1.test_auth_boundaries import synthetic_token

PATHS = ("/products?status=active&limit=25&offset=0",
         "/customers?active_only=true&limit=25&offset=0",
         "/customers?active_only=true&search=Synthetic&limit=25&offset=0")


class CatalogHttpTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)

        @event.listens_for(engine, "connect")
        def functions(conn, _):
            conn.create_function("set_config", 3, lambda _, value, local: value)
            conn.create_function("now", 0, lambda: "2026-01-01")
            conn.execute("ATTACH ':memory:' AS public")
            conn.execute("CREATE TABLE public.revoked_access_tokens(token_hash TEXT, expires_at TEXT)")

        Base.metadata.create_all(engine)
        self.factory = sessionmaker(engine)
        self.engine = engine
        self.tokens = {}
        for tenant in (1, 2):
            with self.factory() as db:
                b, role, user, category, sid = [uuid5(NAMESPACE_URL, f"catalog-test/{tenant}/{n}") for n in range(5)]
                db.add_all([Business(id=b, name="Test"), Role(id=role, business_id=b, name="Test"),
                            Profile(id=user, business_id=b, name="Test", role_id=role),
                            Category(id=category, business_id=b, name="Test")])
                for i in range(32):
                    key = uuid5(NAMESPACE_URL, f"catalog-test/{tenant}/row/{i}")
                    name = f"Synthetic {i:02}"
                    db.add(Product(id=key, business_id=b, category_id=category, name=name, sku=str(i),
                                   barcode=f"{tenant}-{i}", selling_price=2, cost_price=1, tax_rate=0))
                    db.add(Customer(id=key, business_id=b, name=name))
                db.flush()
                token = synthetic_token(str(sid))
                self.tokens[token] = (user, b)
                session_revocation.register_app_session(db, token, SimpleNamespace(id=user, business_id=b, role_id=role))
        self.counts = Counter()
        for name in ("checkout", "checkin", "before_cursor_execute"):
            event.listen(engine, name, lambda *args, key=name: self.counts.update([key]))
        stack = self.enterContext(ExitStack())
        for module in (dependencies, session_revocation, connection):
            stack.enter_context(patch.object(module, "SessionLocal", self.factory))
        provider = stack.enter_context(patch.object(dependencies, "new_auth_client"))
        self.verify = provider.return_value.auth.get_user
        def verify(token):
            self.assertEqual(self.counts["checkout"], self.counts["checkin"])
            return SimpleNamespace(user=SimpleNamespace(id=self.tokens[token][0]))
        self.verify.side_effect = verify
        self.client = stack.enter_context(TestClient(app))

    def request(self, path, token):
        self.counts.clear()
        return self.client.get(path, headers={"Authorization": "Bearer " + token})

    def test_pages(self):
        for token, (_, business) in self.tokens.items():
            for path in PATHS:
                response = self.request(path, token)
                self.assertEqual(response.status_code, 200)
                rows = response.json()
                self.assertEqual([row["name"] for row in rows], [f"Synthetic {n:02}" for n in range(25)])
                self.assertEqual({row["business_id"] for row in rows}, {str(business)})
                self.assertEqual(self.counts, {"checkout": 2, "checkin": 2, "before_cursor_execute": 5})

    def test_denials_and_transaction_cleanup(self):
        token, (user, _) = next(iter(self.tokens.items()))
        for field, value, expected in (("is_platform_admin", True, 403), ("status", "inactive", 403),
                                       ("session_epoch", 99, 401)):
            with self.factory.begin() as db:
                row = db.get(Profile, user)
                old = getattr(row, field)
                setattr(row, field, value)
            for path in PATHS[:2]:
                self.assertEqual(self.request(path, token).status_code, expected)
                self.assertEqual(self.counts["checkout"], self.counts["checkin"])
            with self.factory.begin() as db:
                setattr(db.get(Profile, user), field, old)
        with self.factory.begin() as db:
            db.execute(text("INSERT INTO public.revoked_access_tokens VALUES (:digest, '2099-01-01')"),
                       {"digest": session_revocation.token_hash(token)})
        self.verify.reset_mock()
        for path in PATHS[:2]:
            self.assertEqual(self.request(path, token).status_code, 401)
            self.assertEqual(self.counts, {"checkout": 1, "checkin": 1, "before_cursor_execute": 1})
        self.verify.assert_not_called()

    def test_failed_collection_read_releases_connection(self):
        def fail_query(conn, cursor, sql, *args):
            if "FROM products" in sql or "FROM customers" in sql:
                raise RuntimeError("synthetic read failure")
        token = next(iter(self.tokens))
        event.listen(self.engine, "before_cursor_execute", fail_query)
        try:
            for path in PATHS[:2]:
                with self.assertRaisesRegex(RuntimeError, "synthetic read failure"):
                    self.request(path, token)
                self.assertEqual(self.counts["checkout"], self.counts["checkin"])
        finally:
            event.remove(self.engine, "before_cursor_execute", fail_query)
        self.assertEqual(self.request(PATHS[0], token).status_code, 200)

    def benchmark(self):
        token = next(iter(self.tokens))
        for path in PATHS:
            times = []
            for _ in range(31):
                start = perf_counter()
                response = self.request(path, token)
                times.append((perf_counter() - start) * 1000)
                self.assertEqual(response.status_code, 200)
            warm = times[1:]
            print(path.split("?")[0], "first/warm p50/p95 ms",
                  *(round(t, 2) for t in (times[0], median(warm), sorted(warm)[ceil(.95 * len(warm))-1])),
                  dict(self.counts))


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        case = CatalogHttpTests()
        try:
            case.setUp()
            case.benchmark()
        finally:
            case.doCleanups()
    else:
        unittest.main()
