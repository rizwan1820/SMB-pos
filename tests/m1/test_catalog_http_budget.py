"""HTTP contract and connection budgets. Only the Auth provider and PostgreSQL GUCs are simulated."""
from tests.m1.sqlite_supplier_codes import install_supplier_codes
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
        self.addCleanup(install_supplier_codes(engine))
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

    def test_count_enabled_pages(self):
        for token, (_, business) in self.tokens.items():
            for endpoint in ("/products", "/customers"):
                for offset, expected_length in ((0, 25), (25, 7), (50, 0)):
                    with self.subTest(endpoint=endpoint, offset=offset):
                        response = self.request(
                            f"{endpoint}?limit=25&offset={offset}&include_total=true",
                            token,
                        )
                        self.assertEqual(response.status_code, 200)
                        data = response.json()
                        self.assertIsInstance(data, dict)
                        self.assertEqual(data["total"], 32)
                        self.assertEqual(data["limit"], 25)
                        self.assertEqual(data["offset"], offset)
                        self.assertEqual(len(data["items"]), expected_length)
                        self.assertTrue(all(
                            row["business_id"] == str(business)
                            for row in data["items"]
                        ))
                        self.assertEqual(self.counts, {
                            "checkout": 2,
                            "checkin": 2,
                            "before_cursor_execute": 6,
                        })

    def test_filtered_pagination_totals(self):
        token = next(iter(self.tokens))
        for endpoint in ("/products", "/customers"):
            response = self.request(
                f"{endpoint}?search=Synthetic%200&limit=5&include_total=true",
                token,
            )
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertIsInstance(data, dict)
            self.assertEqual(data["total"], 10)
            self.assertEqual(len(data["items"]), 5)

    def test_paginated_descending_sort(self):
        token = next(iter(self.tokens))
        for endpoint in ("/products", "/customers"):
            response = self.request(
                f"{endpoint}?limit=10&include_total=true&sort_by=name&sort_order=desc",
                token,
            )
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertIsInstance(data, dict)
            self.assertEqual(
                [row["name"] for row in data["items"]],
                [f"Synthetic {n:02}" for n in range(31, 21, -1)],
            )

    def test_invalid_pagination_parameters(self):
        token = next(iter(self.tokens))
        for endpoint in ("/products", "/customers"):
            for params in (
                "limit=101",
                "limit=0",
                "offset=-1",
                "sort_by=invalid",
                "sort_order=invalid",
            ):
                with self.subTest(endpoint=endpoint, params=params):
                    response = self.request(
                        f"{endpoint}?include_total=true&{params}",
                        token,
                    )
                    self.assertEqual(response.status_code, 422)



    def test_duplicate_names_have_stable_pages(self):
        token, (_, business) = next(iter(self.tokens.items()))

        with self.factory.begin() as db:
            for model in (Product, Customer):
                rows = db.query(model).filter(
                    model.business_id == business
                ).all()
                for row in rows:
                    row.name = "Duplicate"

        for endpoint in ("/products", "/customers"):
            ids = []

            for offset in (0, 10, 20, 30):
                response = self.request(
                    f"{endpoint}?include_total=true&limit=10&offset={offset}",
                    token,
                )
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["total"], 32)
                ids.extend(row["id"] for row in data["items"])

            self.assertEqual(len(ids), 32)
            self.assertEqual(len(set(ids)), 32)
            self.assertEqual(ids, sorted(ids))

    def test_status_filtered_totals(self):
        token, (_, business) = next(iter(self.tokens.items()))

        with self.factory.begin() as db:
            for model in (Product, Customer):
                rows = db.query(model).filter(
                    model.business_id == business
                ).order_by(model.id).limit(5).all()

                for row in rows:
                    row.status = "archived"

        for path in (
            "/products?status=active&include_total=true",
            "/customers?active_only=true&include_total=true",
        ):
            response = self.request(path, token)
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["total"], 27)
            self.assertEqual(len(data["items"]), 25)
            self.assertTrue(all(
                row["status"] != "archived"
                for row in data["items"]
            ))

    def test_count_enabled_authorization_denials(self):
        token, (user, _) = next(iter(self.tokens.items()))

        for field, value, expected in (
            ("is_platform_admin", True, 403),
            ("status", "inactive", 403),
            ("session_epoch", 99, 401),
        ):
            with self.factory.begin() as db:
                row = db.get(Profile, user)
                old = getattr(row, field)
                setattr(row, field, value)

            for endpoint in ("/products", "/customers"):
                response = self.request(
                    f"{endpoint}?include_total=true", token
                )
                self.assertEqual(response.status_code, expected)
                self.assertEqual(
                    self.counts["checkout"], self.counts["checkin"]
                )

            with self.factory.begin() as db:
                setattr(db.get(Profile, user), field, old)

    def test_barcode_priority_respects_management_sort(self):
        token, (_, business) = next(iter(self.tokens.items()))

        with self.factory.begin() as db:
            product = db.query(Product).filter(
                Product.business_id == business,
                Product.name == "Synthetic 31",
            ).one()
            product.barcode = "Synthetic"

        legacy = self.request(
            "/products?search=Synthetic&limit=10", token
        )
        self.assertEqual(legacy.status_code, 200)
        self.assertEqual(legacy.json()[0]["name"], "Synthetic 31")
        self.assertEqual(self.counts, {
            "checkout": 2,
            "checkin": 2,
            "before_cursor_execute": 5,
        })

        managed = self.request(
            "/products?search=Synthetic&limit=10"
            "&include_total=true&sort_by=name&sort_order=asc",
            token,
        )
        self.assertEqual(managed.status_code, 200)
        data = managed.json()
        self.assertEqual(data["total"], 32)
        self.assertEqual(
            [row["name"] for row in data["items"]],
            [f"Synthetic {n:02}" for n in range(10)],
        )
        self.assertEqual(self.counts, {
            "checkout": 2,
            "checkin": 2,
            "before_cursor_execute": 6,
        })

    def test_maximum_page_size(self):
        for token, (_, business) in self.tokens.items():
            for endpoint in ("/products", "/customers"):
                response = self.request(
                    f"{endpoint}?include_total=true&limit=100",
                    token,
                )
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["total"], 32)
                self.assertEqual(data["limit"], 100)
                self.assertEqual(len(data["items"]), 32)
                self.assertEqual(
                    {row["business_id"] for row in data["items"]},
                    {str(business)},
                )
                self.assertEqual(self.counts, {
                    "checkout": 2,
                    "checkin": 2,
                    "before_cursor_execute": 6,
                })

    def test_category_filter_and_foreign_category(self):
        tenants = list(self.tokens.items())

        with self.factory() as db:
            categories = [
                str(db.query(Category).filter(
                    Category.business_id == business
                ).one().id)
                for _, (_, business) in tenants
            ]

        for index, (token, (_, business)) in enumerate(tenants):
            for category_id, expected in (
                (categories[index], 32),
                (categories[1 - index], 0),
            ):
                response = self.request(
                    f"/products?include_total=true"
                    f"&category_id={category_id}",
                    token,
                )
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["total"], expected)
                self.assertEqual(
                    len(data["items"]), min(expected, 25)
                )
                self.assertTrue(all(
                    row["business_id"] == str(business)
                    for row in data["items"]
                ))

    def test_count_failure_releases_connection(self):
        token = next(iter(self.tokens))

        def fail_count(conn, cursor, sql, *args):
            normalized = sql.lower()
            if "count(" in normalized and (
                "from products" in normalized
                or "from customers" in normalized
            ):
                raise RuntimeError("synthetic count failure")

        event.listen(
            self.engine, "before_cursor_execute", fail_count
        )
        try:
            for endpoint in ("/products", "/customers"):
                with self.assertRaisesRegex(
                    RuntimeError, "synthetic count failure"
                ):
                    self.request(
                        f"{endpoint}?include_total=true", token
                    )
                self.assertEqual(
                    self.counts["checkout"],
                    self.counts["checkin"],
                )
        finally:
            event.remove(
                self.engine, "before_cursor_execute", fail_count
            )

        for endpoint in ("/products", "/customers"):
            self.assertEqual(
                self.request(
                    f"{endpoint}?include_total=true", token
                ).status_code,
                200,
            )


    def seed_batch2(self):
        from app.models.supplier import Supplier
        from app.models.permission import Permission
        from app.models.role_permission import RolePermission

        permission_id = uuid5(NAMESPACE_URL, "batch2/users.read")
        supplier_permission_id = uuid5(
            NAMESPACE_URL, "batch2/suppliers.read"
        )

        with self.factory.begin() as db:
            db.add(Permission(
                id=permission_id, name="users.read"
            ))

            db.add(Permission(
                id=supplier_permission_id,
                name="suppliers.read",
            ))

            for tenant, (token, (user, business)) in enumerate(
                self.tokens.items()
            ):
                role_id = db.get(Profile, user).role_id

                db.add(RolePermission(
                    business_id=business,
                    role_id=role_id,
                    permission_id=permission_id,
                ))

                db.add(RolePermission(
                    business_id=business,
                    role_id=role_id,
                    permission_id=supplier_permission_id,
                ))

                for i in range(120):
                    key = uuid5(
                        NAMESPACE_URL, f"batch2/{tenant}/{i}"
                    )
                    name = f"Batch2 {i:03}"

                    db.add(Supplier(
                        id=key,
                        business_id=business,
                        name=name,
                        contact_person="Synthetic",
                        phone="0000000000",
                        email=f"supplier{i}@example.com",
                        address="Synthetic address",
                        status="active",
                    ))

                    db.add(Category(
                        id=key,
                        business_id=business,
                        name=name,
                        status="active",
                    ))

                    db.add(Profile(
                        id=key,
                        business_id=business,
                        role_id=role_id,
                        name=name,
                        status="active",
                    ))

    def test_batch2_paginated_pages(self):
        self.seed_batch2()

        for token, (_, business) in self.tokens.items():
            for endpoint, total in (
                ("/suppliers", 120),
                ("/categories", 121),
                ("/users", 121),
            ):
                ids = []

                for offset in (0, 100, 200):
                    with self.subTest(endpoint=endpoint, offset=offset):
                        response = self.request(
                            f"{endpoint}?include_total=true"
                            f"&limit=100&offset={offset}"
                            "&sort_by=name&sort_order=asc",
                            token,
                        )
                        self.assertEqual(
                            response.status_code, 200, response.text
                        )
                        data = response.json()
                        self.assertEqual(data["total"], total)
                        self.assertEqual(data["limit"], 100)
                        self.assertEqual(data["offset"], offset)
                        self.assertEqual(
                            len(data["items"]),
                            min(100, max(0, total - offset)),
                        )

                        ids.extend(row["id"] for row in data["items"])

                        self.assertEqual(
                            self.counts["checkout"],
                            self.counts["checkin"],
                        )

                self.assertEqual(len(ids), total)
                self.assertEqual(len(set(ids)), total)

    def test_batch2_search_and_sort(self):
        self.seed_batch2()

        for token in self.tokens:
            for endpoint in (
                "/suppliers", "/categories", "/users"
            ):
                response = self.request(
                    f"{endpoint}?include_total=true"
                    "&search=Batch2%201&limit=10"
                    "&sort_by=name&sort_order=desc",
                    token,
                )

                self.assertEqual(
                    response.status_code, 200, response.text
                )
                data = response.json()
                self.assertEqual(data["total"], 20)
                self.assertEqual(
                    [row["name"] for row in data["items"]],
                    [f"Batch2 {i:03}" for i in range(119, 109, -1)],
                )

    def test_batch2_legacy_contracts(self):
        self.seed_batch2()
        token = next(iter(self.tokens))

        for endpoint, expected in (
            ("/suppliers", 25),
            ("/categories", 121),
            ("/users", 50),
        ):
            response = self.request(endpoint, token)
            self.assertEqual(response.status_code, 200)
            self.assertIsInstance(response.json(), list)
            self.assertEqual(len(response.json()), expected)

        response = self.request(
            "/users?include_permissions=true", token
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["users"]), 50)
        self.assertIn("users.read", response.json()["permissions"])

        response = self.request(
            "/users?include_permissions=true&include_total=true"
            "&limit=25",
            token,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 121)
        self.assertEqual(len(data["items"]), 25)
        self.assertIn("users.read", data["permissions"])

    def test_batch2_invalid_parameters(self):
        self.seed_batch2()
        token = next(iter(self.tokens))

        for endpoint in (
            "/suppliers", "/categories", "/users"
        ):
            for params in (
                "limit=101",
                "limit=0",
                "offset=-1",
                "sort_by=invalid",
                "sort_order=invalid",
            ):
                with self.subTest(endpoint=endpoint, params=params):
                    response = self.request(
                        f"{endpoint}?include_total=true&{params}",
                        token,
                    )
                    self.assertEqual(response.status_code, 422)

    def test_batch2_suppliers_permission_denied(self):
        token = next(iter(self.tokens))

        for params in ("", "?include_total=true"):
            response = self.request("/suppliers" + params, token)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(
                self.counts["checkout"], self.counts["checkin"]
            )

    def test_batch2_users_permission_denied(self):
        token = next(iter(self.tokens))

        for params in (
            "",
            "?include_total=true",
            "?include_total=true&include_permissions=true",
        ):
            response = self.request("/users" + params, token)
            self.assertEqual(response.status_code, 403)
            self.assertEqual(
                self.counts["checkout"], self.counts["checkin"]
            )

    def test_batch2_connection_budgets(self):
        self.seed_batch2()
        token = next(iter(self.tokens))

        for endpoint in (
            "/suppliers", "/categories", "/users",
            "/users?include_permissions=true",
        ):
            separator = "&" if "?" in endpoint else "?"

            legacy = self.request(endpoint, token)
            self.assertEqual(legacy.status_code, 200)
            before = dict(self.counts)

            managed = self.request(
                endpoint + separator + "include_total=true",
                token,
            )
            self.assertEqual(managed.status_code, 200)
            after = dict(self.counts)

            print("\nBUDGET", endpoint, before, "->", after)

            if endpoint == "/suppliers":
                self.assertEqual(before["checkout"], 2)
                self.assertEqual(before["before_cursor_execute"], 6)
                self.assertEqual(after["checkout"], 2)
                self.assertEqual(after["before_cursor_execute"], 7)

            if endpoint == "/categories":
                self.assertEqual(before["checkout"], 2)
                self.assertEqual(before["before_cursor_execute"], 5)
                self.assertEqual(after["checkout"], 2)
                self.assertEqual(after["before_cursor_execute"], 6)

            self.assertEqual(
                before["checkout"], after["checkout"]
            )
            self.assertEqual(
                after["checkout"], after["checkin"]
            )
            self.assertEqual(
                after["before_cursor_execute"],
                before["before_cursor_execute"] + 1,
            )


    def test_batch2_tenant_isolation(self):
        self.seed_batch2()

        for token, (_, business) in self.tokens.items():
            for endpoint in (
                "/suppliers", "/categories", "/users"
            ):
                for offset in (0, 100):
                    response = self.request(
                        f"{endpoint}?include_total=true"
                        f"&limit=100&offset={offset}",
                        token,
                    )
                    self.assertEqual(response.status_code, 200)
                    data = response.json()
                    self.assertTrue(data["items"])
                    self.assertEqual(
                        {row["business_id"] for row in data["items"]},
                        {str(business)},
                    )

    def test_batch2_stable_duplicate_sort(self):
        from app.models.supplier import Supplier

        self.seed_batch2()
        token, (_, business) = next(iter(self.tokens.items()))

        with self.factory.begin() as db:
            for model in (Supplier, Category, Profile):
                rows = db.query(model).filter(
                    model.business_id == business,
                    model.name.like("Batch2%"),
                ).all()
                for row in rows:
                    row.name = "Duplicate"

        for endpoint in (
            "/suppliers", "/categories", "/users"
        ):
            ids = []

            for offset in (0, 50, 100):
                response = self.request(
                    f"{endpoint}?include_total=true"
                    f"&search=Duplicate&limit=50&offset={offset}"
                    "&sort_by=name&sort_order=asc",
                    token,
                )
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["total"], 120)
                ids.extend(row["id"] for row in data["items"])

            self.assertEqual(len(ids), 120)
            self.assertEqual(len(set(ids)), 120)
            self.assertEqual(ids, sorted(ids))

    def test_batch2_count_failure_cleanup(self):
        self.seed_batch2()
        token = next(iter(self.tokens))

        def fail_count(conn, cursor, sql, *args):
            normalized = sql.lower()
            if "count(" in normalized and any(
                f"from {table}" in normalized
                for table in ("suppliers", "categories", "profiles")
            ):
                raise RuntimeError("synthetic batch2 count failure")

        event.listen(
            self.engine, "before_cursor_execute", fail_count
        )

        try:
            for endpoint in (
                "/suppliers", "/categories", "/users"
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "synthetic batch2 count failure"
                ):
                    self.request(
                        f"{endpoint}?include_total=true", token
                    )

                self.assertEqual(
                    self.counts["checkout"],
                    self.counts["checkin"],
                )
        finally:
            event.remove(
                self.engine, "before_cursor_execute", fail_count
            )

        for endpoint in (
            "/suppliers", "/categories", "/users"
        ):
            self.assertEqual(
                self.request(
                    f"{endpoint}?include_total=true", token
                ).status_code,
                200,
            )

    def test_batch2_authorization_denials(self):
        self.seed_batch2()
        token, (user, _) = next(iter(self.tokens.items()))

        for field, value, expected in (
            ("is_platform_admin", True, 403),
            ("status", "inactive", 403),
            ("session_epoch", 99, 401),
        ):
            with self.factory.begin() as db:
                row = db.get(Profile, user)
                old = getattr(row, field)
                setattr(row, field, value)

            try:
                for endpoint in (
                    "/suppliers", "/categories", "/users"
                ):
                    response = self.request(
                        f"{endpoint}?include_total=true", token
                    )
                    self.assertEqual(
                        response.status_code, expected
                    )
                    self.assertEqual(
                        self.counts["checkout"],
                        self.counts["checkin"],
                    )
            finally:
                with self.factory.begin() as db:
                    setattr(db.get(Profile, user), field, old)

    def seed_supplier_product_http(self):
        from app.models.supplier import Supplier
        from app.models.product_supplier import ProductSupplier

        self.seed_batch2()
        token, (user, business) = next(iter(self.tokens.items()))

        with self.factory.begin() as db:
            product = db.query(Product).filter_by(
                business_id=business
            ).first()

            supplier = db.query(Supplier).filter_by(
                business_id=business
            ).first()

            supplier.cnic = "1234567890123"

            product_id = product.id
            supplier_id = supplier.id

            db.add(ProductSupplier(
                business_id=business,
                product_id=product_id,
                supplier_id=supplier_id,
            ))

        return token, user, business, product_id, supplier_id

    def test_supplier_product_http_budget(self):
        token, _, _, product_id, _ = self.seed_supplier_product_http()

        response = self.request(
            f"/products/{product_id}/suppliers", token
        )

        self.assertEqual(response.status_code, 200)
        print("\nBUDGET product-linked suppliers", dict(self.counts))

        self.assertEqual(self.counts["checkout"], 2)
        self.assertEqual(self.counts["checkin"], 2)
        self.assertEqual(self.counts["before_cursor_execute"], 7)

    def test_supplier_profile_join_http_budget(self):
        from app.models.supplier import Supplier
        from app.models.supplier_category import SupplierCategory
        token, _, business, _, supplier_id = self.seed_supplier_product_http()
        with self.factory.begin() as db:
            category = SupplierCategory(business_id=business, name="Joined category", status="archived")
            db.add(category)
            db.flush()
            db.get(Supplier, supplier_id).category_id = category.id
        response = self.request(f"/suppliers/{supplier_id}", token)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["category_name"], "Joined category")
        self.assertEqual(response.json()["category_status"], "archived")
        self.assertNotIn("cnic", response.json())
        self.assertEqual(response.json()["cnic_masked"], "*********0123")
        print("\nBUDGET supplier profile joined category", dict(self.counts))
        self.assertEqual(self.counts["checkout"], 2)
        self.assertEqual(self.counts["checkin"], 2)
        self.assertEqual(self.counts["before_cursor_execute"], 6)

    def test_workspace_permission_seed_tenant_isolation(self):
        from app.models.role_permission import RolePermission
        self.seed_batch2()
        tokens = list(self.tokens)
        _, other_business = self.tokens[tokens[1]]
        with self.factory.begin() as db:
            db.query(RolePermission).filter(RolePermission.business_id == other_business).delete()
        for path in ("/me?include_permissions=true", "/workspace/bootstrap?include_permissions=true"):
            allowed = self.request(path, tokens[0])
            self.assertEqual(allowed.status_code, 200, allowed.text)
            self.assertIn("suppliers.read", allowed.json()["permissions"])
            denied = self.request(path, tokens[1])
            self.assertEqual(denied.status_code, 200, denied.text)
            self.assertEqual(denied.json()["permissions"], [])
            self.assertIn("no-store", denied.headers["cache-control"])

    def test_workspace_permission_seed_rejects_stale_session(self):
        self.seed_batch2()
        token, (user, _) = next(iter(self.tokens.items()))
        with self.factory.begin() as db:
            db.get(Profile, user).session_epoch += 1
        for path in ("/me?include_permissions=true", "/workspace/bootstrap?include_permissions=true"):
            response = self.request(path, token)
            self.assertEqual(response.status_code, 401)
            self.assertNotIn("permissions", response.json())
            self.assertIn("no-store", response.headers["cache-control"])

    def test_supplier_product_http_masking(self):
        token, _, business, product_id, supplier_id = (
            self.seed_supplier_product_http()
        )

        response = self.request(
            f"/products/{product_id}/suppliers", token
        )

        self.assertEqual(response.status_code, 200)
        rows = response.json()
        self.assertEqual(len(rows), 1)

        row = rows[0]
        self.assertEqual(row["id"], str(supplier_id))
        self.assertEqual(row["business_id"], str(business))
        self.assertEqual(row["cnic_masked"], "*********0123")

        for field in ("cnic", "ntn", "strn"):
            self.assertNotIn(field, row)

        self.assertNotIn("1234567890123", response.text)

    def test_supplier_product_http_foreign_tenant(self):
        token, _, _, product_id, _ = self.seed_supplier_product_http()
        foreign_token = next(t for t in self.tokens if t != token)

        response = self.request(
            f"/products/{product_id}/suppliers", foreign_token
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.counts["checkout"], self.counts["checkin"])

    def test_supplier_product_http_permission_denied(self):
        from app.models.permission import Permission
        from app.models.role_permission import RolePermission

        token, user, business, product_id, _ = (
            self.seed_supplier_product_http()
        )

        with self.factory.begin() as db:
            role_id = db.get(Profile, user).role_id
            permission = db.query(Permission).filter_by(
                name="suppliers.read"
            ).one()

            db.query(RolePermission).filter_by(
                business_id=business,
                role_id=role_id,
                permission_id=permission.id,
            ).delete()

        response = self.request(
            f"/products/{product_id}/suppliers", token
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.counts["checkout"], self.counts["checkin"])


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
