import unittest

from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app
from app.auth.dependencies import (
    get_current_user,
    get_tenant_read,
)
from app.services import (
    supplier_service,
    supplier_category_service,
)
from datetime import datetime, timezone


class SupplierHttpSecurityTests(unittest.TestCase):

    def setUp(self):
        previous = app.dependency_overrides.copy()

        self.addCleanup(
            self.restore_overrides, previous
        )

        app.dependency_overrides[get_current_user] = (
            lambda: object()
        )

        app.dependency_overrides[get_tenant_read] = (
            lambda: (object(), object())
        )

        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def restore_overrides(self, previous):
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)

    def assert_no_store(self, response):
        self.assertEqual(
            response.headers.get("cache-control"),
            "private, no-store",
        )

    def test_category_profile_success_not_cached(self):
        category_id = uuid4()
        now = datetime.now(timezone.utc)

        with patch.object(
            supplier_category_service,
            "get_category_profile",
            return_value={
                "id": category_id,
                "name": "Synthetic category",
                "status": "archived",
                "version": 2,
                "created_at": now,
                "updated_at": now,
            },
        ) as lookup:
            response = self.client.get(
                f"/supplier-categories/{category_id}"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], str(category_id))
        self.assertEqual(response.json()["status"], "archived")
        self.assertEqual(lookup.call_args.args[2], category_id)
        self.assert_no_store(response)

    def test_category_profile_permission_denied(self):
        with patch.object(
            supplier_category_service,
            "get_category_profile",
            side_effect=HTTPException(403, "Permission denied"),
        ):
            response = self.client.get(
                f"/supplier-categories/{uuid4()}"
            )

        self.assertEqual(response.status_code, 403)
        self.assert_no_store(response)

    def test_category_profile_not_found(self):
        with patch.object(
            supplier_category_service,
            "get_category_profile",
            side_effect=HTTPException(
                404, "Supplier category not found"
            ),
        ):
            response = self.client.get(
                f"/supplier-categories/{uuid4()}"
            )

        self.assertEqual(response.status_code, 404)
        self.assert_no_store(response)

    def test_category_profile_invalid_uuid_sanitized(self):
        sensitive = "SYNTHETIC-PRIVATE-CATEGORY-ID"

        with patch.object(
            supplier_category_service,
            "get_category_profile",
        ) as lookup:
            response = self.client.get(
                f"/supplier-categories/{sensitive}"
            )

            lookup.assert_not_called()

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_sensitive_body_validation(self):
        sensitive = "SYNTHETIC-CNIC-" * 10

        response = self.client.post(
            "/suppliers",
            headers={"Idempotency-Key": str(uuid4())},
            json={
                "name": "Synthetic supplier",
                "cnic": sensitive,
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

        for error in response.json()["detail"]:
            self.assertNotIn("input", error)
            self.assertNotIn("ctx", error)

    def test_unknown_sensitive_field_not_echoed(self):
        sensitive = "SYNTHETIC-PRIVATE-FIELD"

        response = self.client.post(
            "/suppliers",
            headers={"Idempotency-Key": str(uuid4())},
            json={
                "name": "Synthetic supplier",
                sensitive: "private-value",
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assertNotIn("private-value", response.text)
        self.assert_no_store(response)

    def test_invalid_idempotency_header(self):
        sensitive = "SYNTHETIC-PRIVATE-KEY"

        response = self.client.post(
            "/suppliers",
            headers={"Idempotency-Key": sensitive},
            json={"name": "Synthetic supplier"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_invalid_supplier_path(self):
        sensitive = "SYNTHETIC-PRIVATE-ID"

        response = self.client.get(
            f"/suppliers/{sensitive}"
        )

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_invalid_category_query(self):
        sensitive = "SYNTHETIC-PRIVATE-STATUS"

        response = self.client.get(
            "/supplier-categories",
            params={"status": sensitive},
        )

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_successful_supplier_response_not_cached(self):
        with patch.object(
            supplier_service,
            "get_suppliers_in_transaction",
            return_value=[],
        ):
            response = self.client.get("/suppliers")

        self.assertEqual(response.status_code, 200)
        self.assert_no_store(response)

    def test_permission_denial_not_cached(self):
        with patch.object(
            supplier_service,
            "get_suppliers_in_transaction",
            side_effect=HTTPException(
                403, "Permission denied"
            ),
        ):
            response = self.client.get("/suppliers")

        self.assertEqual(response.status_code, 403)
        self.assert_no_store(response)

    def test_database_error_is_sanitized(self):
        sensitive = "SYNTHETIC-PRIVATE-DATABASE-VALUE"

        error = OperationalError(
            "SELECT synthetic_column",
            {"value": sensitive},
            RuntimeError(sensitive),
        )

        with patch.object(
            supplier_service,
            "get_suppliers_in_transaction",
            side_effect=error,
        ):
            response = self.client.get("/suppliers")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {"detail": "Database operation failed"},
        )

        self.assertNotIn(sensitive, response.text)
        self.assertNotIn("SELECT", response.text)
        self.assert_no_store(response)

    def test_unrelated_endpoint_unchanged(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"message": "API is running"},
        )

        self.assertNotEqual(
            response.headers.get("cache-control"),
            "private, no-store",
        )



    def test_reactivation_success(self):
        supplier_id = uuid4()
        now = datetime.now(timezone.utc)

        with patch.object(
            supplier_service,
            "reactivate_supplier",
            return_value={
                "id": supplier_id,
                "business_id": uuid4(),
                "supplier_code": "SUP-000001",
                "name": "Synthetic supplier",
                "status": "active",
                "version": 3,
                "created_at": now,
                "updated_at": now,
                "cnic": "SYNTHETIC-PRIVATE-CNIC",
                "cnic_masked": "*********8901",
            },
        ) as reactivate:
            response = self.client.patch(
                f"/suppliers/{supplier_id}/reactivate",
                json={"version": 2},
            )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["id"], str(supplier_id))
        self.assertEqual(result["supplier_code"], "SUP-000001")
        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 3)
        self.assertNotIn("cnic", result)
        self.assertEqual(result["cnic_masked"], "*********8901")
        self.assertEqual(reactivate.call_args.args[0], supplier_id)
        self.assertEqual(reactivate.call_args.args[1].version, 2)
        reactivate.assert_called_once()
        self.assert_no_store(response)

    def test_reactivation_permission_denied(self):
        with patch.object(
            supplier_service,
            "reactivate_supplier",
            side_effect=HTTPException(403, "Permission denied"),
        ):
            response = self.client.patch(
                f"/suppliers/{uuid4()}/reactivate",
                json={"version": 2},
            )

        self.assertEqual(response.status_code, 403)
        self.assert_no_store(response)

    def test_reactivation_not_found(self):
        with patch.object(
            supplier_service,
            "reactivate_supplier",
            side_effect=HTTPException(404, "Supplier not found"),
        ):
            response = self.client.patch(
                f"/suppliers/{uuid4()}/reactivate",
                json={"version": 2},
            )

        self.assertEqual(response.status_code, 404)
        self.assert_no_store(response)

    def test_reactivation_version_conflict(self):
        with patch.object(
            supplier_service,
            "reactivate_supplier",
            side_effect=HTTPException(
                409,
                "Supplier has changed. Reload before retrying.",
            ),
        ):
            response = self.client.patch(
                f"/suppliers/{uuid4()}/reactivate",
                json={"version": 2},
            )

        self.assertEqual(response.status_code, 409)
        self.assert_no_store(response)

    def test_reactivation_invalid_version(self):
        with patch.object(
            supplier_service,
            "reactivate_supplier",
        ) as reactivate:
            for payload in (
                {},
                {"version": 0},
                {"version": "2"},
                {"version": True},
                {"version": 2147483648},
            ):
                with self.subTest(payload=payload):
                    response = self.client.patch(
                        f"/suppliers/{uuid4()}/reactivate",
                        json=payload,
                    )

                    self.assertEqual(response.status_code, 422)
                    self.assert_no_store(response)

            reactivate.assert_not_called()

    def test_reactivation_rejects_extra_fields(self):
        sensitive = "SYNTHETIC-PRIVATE-VALUE"

        with patch.object(
            supplier_service,
            "reactivate_supplier",
        ) as reactivate:
            response = self.client.patch(
                f"/suppliers/{uuid4()}/reactivate",
                json={
                    "version": 2,
                    "supplier_code": sensitive,
                    "status": "active",
                },
            )

            reactivate.assert_not_called()

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_reactivation_invalid_uuid(self):
        sensitive = "SYNTHETIC-PRIVATE-SUPPLIER-ID"

        with patch.object(
            supplier_service,
            "reactivate_supplier",
        ) as reactivate:
            response = self.client.patch(
                f"/suppliers/{sensitive}/reactivate",
                json={"version": 2},
            )

            reactivate.assert_not_called()

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(sensitive, response.text)
        self.assert_no_store(response)

    def test_reactivation_database_error_sanitized(self):
        sensitive = "SYNTHETIC-PRIVATE-DATABASE-VALUE"

        error = OperationalError(
            "UPDATE synthetic_table",
            {"value": sensitive},
            RuntimeError(sensitive),
        )

        with patch.object(
            supplier_service,
            "reactivate_supplier",
            side_effect=error,
        ):
            response = self.client.patch(
                f"/suppliers/{uuid4()}/reactivate",
                json={"version": 2},
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {"detail": "Database operation failed"},
        )
        self.assertNotIn(sensitive, response.text)
        self.assertNotIn("UPDATE", response.text)
        self.assert_no_store(response)


if __name__ == "__main__":
    unittest.main()
