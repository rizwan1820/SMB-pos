"""Offline dashboard HTTP and role policy checks; no PostgreSQL/RLS claim."""
import unittest

from sqlalchemy import select

from app.models.permission import Permission
from app.models.role_permission import RolePermission
from tests.m1 import test_catalog_http_budget as catalog_fixture


class DashboardAuthorizationTests(unittest.TestCase):
    setUp = catalog_fixture.CatalogHttpTests.setUp
    request = catalog_fixture.CatalogHttpTests.request
    def test_dashboard_denial_keeps_workspace_and_skips_aggregates(self):
        token = next(iter(self.tokens))
        for path, status in (("/workspace/bootstrap", 200), ("/reports/dashboard", 403)):
            response = self.request(path, token)
            self.assertEqual(response.status_code, status)
            self.assertIn("no-store", response.headers.get("cache-control", ""))
            self.assertEqual(self.counts["checkout"], 2)
            self.assertEqual(self.counts["before_cursor_execute"], 5)
            if status == 200:
                self.assertFalse(response.json()["dashboard_allowed"])
                self.assertIsNone(response.json()["dashboard"])
                self.assertEqual(response.json()["actor"]["id"], str(self.tokens[token][0]))
        self.assertEqual(self.request("/products", token).status_code, 200)

    def test_explicit_grant_scopes_both_paths_and_denies_other_tenant(self):
        from uuid import uuid4
        from app.models.profile import Profile
        token, (user, business) = next(iter(self.tokens.items()))
        with self.factory.begin() as db:
            permission = Permission(id=uuid4(), name="report.dashboard")
            db.add(permission)
            db.add(RolePermission(business_id=business, role_id=db.get(Profile, user).role_id,
                                  permission_id=permission.id))
        results = []
        for path in ("/workspace/bootstrap", "/reports/dashboard"):
            response = self.request(path, token)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers.get("cache-control"), "private, no-store")
            self.assertEqual(self.counts["before_cursor_execute"], 6)
            self.assertEqual(self.counts["checkout"], 2)
            results.append(response.json())
        self.assertTrue(results[0]["dashboard_allowed"])
        self.assertEqual(results[0]["dashboard"], results[1])
        other = list(self.tokens)[1]
        self.assertEqual(self.request("/reports/dashboard", other).status_code, 403)
        with self.factory.begin() as db:
            grant = db.execute(select(RolePermission).where(RolePermission.business_id == business)).scalar_one()
            db.delete(grant)
        self.assertEqual(self.request("/reports/dashboard", token).status_code, 403)
        self.assertIsNone(self.request("/workspace/bootstrap", token).json()["dashboard"])

    def test_all_dashboard_http_errors_are_noncacheable(self):
        for path in ("/workspace/bootstrap", "/reports/dashboard"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 401)
            self.assertIn("no-store", response.headers.get("cache-control", ""))

    def test_dashboard_paths_reject_old_epoch_even_with_current_grant(self):
        from uuid import uuid4
        from app.models.profile import Profile
        token, (user, business) = next(iter(self.tokens.items()))
        with self.factory.begin() as db:
            profile = db.get(Profile, user)
            permission = Permission(id=uuid4(), name="report.dashboard")
            db.add(permission)
            db.add(RolePermission(business_id=business, role_id=profile.role_id,
                                  permission_id=permission.id))
        for path in ("/workspace/bootstrap", "/reports/dashboard"):
            self.assertEqual(self.request(path, token).status_code, 200)
        with self.factory.begin() as db:
            db.get(Profile, user).session_epoch += 1
        for path in ("/workspace/bootstrap", "/reports/dashboard"):
            response = self.request(path, token)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers.get("cache-control"), "private, no-store")
            self.assertEqual(self.counts["checkout"], self.counts["checkin"])

    def test_role_put_preflight_preserves_origin_and_header_restrictions(self):
        # Browsers preflight without credentials, announcing the authenticated PUT headers.
        path = "/roles/00000000-0000-0000-0000-000000000001"
        headers = {"Origin": "http://localhost:3000",
                   "Access-Control-Request-Method": "PUT",
                   "Access-Control-Request-Headers": "authorization,content-type"}
        response = self.client.options(path, headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], headers["Origin"])
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")
        self.assertIn("PUT", response.headers["access-control-allow-methods"].split(", "))
        self.assertNotIn("*", response.headers["access-control-allow-headers"])
        for overrides in ({"Origin": "https://untrusted.invalid"},
                          {"Access-Control-Request-Headers": "authorization,x-unapproved"},
                          {"Access-Control-Request-Method": "TRACE"}):
            with self.subTest(overrides=overrides):
                denied = self.client.options(path, headers={**headers, **overrides})
                self.assertEqual(denied.status_code, 400)
                if "Origin" in overrides:
                    self.assertNotIn("access-control-allow-origin", denied.headers)
        self.verify.assert_not_called()
        self.assertEqual(self.counts["checkout"], 0)


if __name__ == "__main__":
    unittest.main()
