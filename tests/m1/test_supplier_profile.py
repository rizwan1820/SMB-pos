from tests.m1.sqlite_supplier_codes import install_supplier_codes
from tests.m1.sqlite_supplier_audit import install_supplier_audit
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.schemas.supplier import (
    SupplierVersionedUpdate,
    SupplierArchive,
    SupplierReactivate,
)
from app.services import supplier_service as service


class SupplierProfileTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(install_supplier_codes(self.engine))
        install_supplier_audit(self, self.engine)
        self.addCleanup(self.engine.dispose)

        for model in (SupplierCategory, Supplier):
            model.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.addCleanup(self.db.close)

        self.actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        self.row = Supplier(
            business_id=self.actor.business_id,
            name="Synthetic Supplier",
            phone="03001234567",
            cnic="0012345678901",
            status="active",
            version=1,
        )

        self.db.add(self.row)
        self.db.commit()

        self.authorization = self.enterContext(
            patch.object(service, "authorize_product_mutation")
        )

        self.enterContext(
            patch.object(
                service,
                "authorize_product_read",
                side_effect=self.authorization,
            )
        )

    def update(self, version=1, **fields):
        return service.update_supplier_in_transaction(
            self.db,
            self.row.id,
            SupplierVersionedUpdate(
                version=version, **fields
            ),
            self.actor,
        )

    def archive(self, version=1):
        return service.archive_supplier_in_transaction(
            self.db,
            self.row.id,
            SupplierArchive(version=version),
            self.actor,
        )

    def test_profile_masks_identifiers(self):
        result = service.get_supplier_profile(
            self.db, self.actor, self.row.id
        )

        self.assertNotIn("cnic", result)
        self.assertEqual(
            result["cnic_masked"], "*********8901"
        )

    def test_profile_category_states_and_single_domain_select(self):
        category = SupplierCategory(business_id=self.actor.business_id, name="Synthetic category", status="active")
        self.db.add(category)
        self.db.flush()
        self.row.category_id = category.id
        self.db.flush()
        supplier_id = self.row.id
        statements = []
        def capture(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(self.engine, "before_cursor_execute", capture)
        self.addCleanup(event.remove, self.engine, "before_cursor_execute", capture)
        for status in ("active", "archived"):
            category.status = status
            self.db.flush()
            statements.clear()
            result = service.get_supplier_profile(self.db, self.actor, supplier_id)
            self.assertEqual(result["category_name"], category.name)
            self.assertEqual(result["category_status"], status)
            self.assertEqual(len(statements), 1)
            self.assertIn("LEFT OUTER JOIN", statements[0])

    def test_profile_unassigned_category(self):
        result = service.get_supplier_profile(self.db, self.actor, self.row.id)
        self.assertIsNone(result["category_name"])
        self.assertIsNone(result["category_status"])

    def test_profile_cannot_disclose_foreign_category(self):
        category = SupplierCategory(business_id=uuid4(), name="Other tenant secret", status="active")
        self.db.add(category)
        self.db.flush()
        # Deliberately corrupt SQLite fixture: the application join must fail closed.
        self.row.category_id = category.id
        self.db.flush()
        result = service.get_supplier_profile(self.db, self.actor, self.row.id)
        self.assertIsNone(result["category_name"])
        self.assertIsNone(result["category_status"])

    def test_profile_missing_supplier(self):
        with self.assertRaises(HTTPException) as error:
            service.get_supplier_profile(self.db, self.actor, uuid4())
        self.assertEqual(error.exception.status_code, 404)

    def test_only_profile_route_exposes_joined_fields(self):
        from app.routes.suppliers import router
        from app.schemas.supplier import SupplierListItem, SupplierProfileResponse
        routes = {(route.path, method): route.response_model for route in router.routes for method in route.methods}
        self.assertIs(routes[("/suppliers/{supplier_id}", "GET")], SupplierProfileResponse)
        for path, method in (("/suppliers/{supplier_id}", "PATCH"), ("/suppliers/{supplier_id}/archive", "PATCH"), ("/suppliers/{supplier_id}/reactivate", "PATCH")):
            self.assertIs(routes[(path, method)], SupplierListItem)
        result = self.update(name="Changed")
        self.assertNotIn("category_name", result)
        self.assertNotIn("category_status", result)

    def test_update_increments_version(self):
        result = self.update(name="Updated Supplier")

        self.assertEqual(result["version"], 2)
        self.assertEqual(result["name"], "Updated Supplier")
        self.assertNotIn("cnic", result)

    def test_stale_version_rejected(self):
        self.update(name="First update")

        with self.assertRaises(HTTPException) as error:
            self.update(name="Second update")

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.name, "First update")

    def test_noop_preserves_version(self):
        result = self.update(name="Synthetic Supplier")
        self.assertEqual(result["version"], 1)

    def test_explicit_null_clears_optional_field(self):
        result = self.update(phone=None)

        self.assertIsNone(result["phone"])
        self.assertEqual(result["version"], 2)

    def test_omitted_fields_preserved(self):
        result = self.update(name="Updated Supplier")

        self.assertEqual(result["phone"], "03001234567")

    def test_invalid_category_rejected(self):
        with self.assertRaises(HTTPException) as error:
            self.update(category_id=uuid4())

        self.assertEqual(error.exception.status_code, 422)
        self.assertEqual(self.row.version, 1)

    def test_active_category_assignment(self):
        category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Hardware",
            status="active",
        )

        self.db.add(category)
        self.db.flush()

        result = self.update(category_id=category.id)

        self.assertEqual(result["category_id"], category.id)
        self.assertEqual(result["version"], 2)

    def test_foreign_category_rejected(self):
        category = SupplierCategory(
            business_id=uuid4(),
            name="Foreign category",
            status="active",
        )

        self.db.add(category)
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.update(category_id=category.id)

        self.assertEqual(error.exception.status_code, 422)

    def test_archived_category_rejected(self):
        category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Archived category",
            status="archived",
        )

        self.db.add(category)
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.update(category_id=category.id)

        self.assertEqual(error.exception.status_code, 422)

    def test_inactive_supplier_can_be_archived(self):
        self.row.status = "inactive"
        self.db.flush()
        code = self.row.supplier_code

        result = self.archive()

        self.assertEqual(result["status"], "archived")
        self.assertEqual(result["version"], 2)
        self.assertEqual(result["supplier_code"], code)

    def test_inactive_supplier_can_be_reactivated(self):
        self.row.status = "inactive"
        self.db.flush()
        code = self.row.supplier_code

        result = self.reactivate(version=1)

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 2)
        self.assertEqual(result["supplier_code"], code)
        self.assertEqual(result["id"], self.row.id)

    def test_inactive_supplier_cannot_be_edited(self):
        self.row.status = "inactive"
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.update(name="Prohibited update")

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.version, 1)

    def test_inactive_supplier_stale_reactivation_rejected(self):
        self.row.status = "inactive"
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.reactivate(version=2)

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.status, "inactive")
        self.assertEqual(self.row.version, 1)

    def test_archive_increments_version(self):
        result = self.archive()

        self.assertEqual(result["status"], "archived")
        self.assertEqual(result["version"], 2)
        self.assertNotIn("cnic", result)

    def test_stale_archive_rejected(self):
        self.update(name="Updated Supplier")

        with self.assertRaises(HTTPException) as error:
            self.archive(version=1)

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.status, "active")

    def test_repeated_archive_preserves_version(self):
        self.archive()
        result = self.archive(version=2)

        self.assertEqual(result["version"], 2)

    def test_archived_supplier_cannot_be_edited(self):
        self.archive()

        with self.assertRaises(HTTPException) as error:
            self.update(version=2, name="Changed")

        self.assertEqual(error.exception.status_code, 409)

    def test_status_cannot_be_updated_directly(self):
        with self.assertRaises(HTTPException) as error:
            self.update(status="archived")

        self.assertEqual(error.exception.status_code, 422)

    def test_cross_tenant_operations_denied(self):
        foreign_actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        operations = (
            lambda: service.get_supplier_profile(
                self.db, foreign_actor, self.row.id
            ),
            lambda: service.update_supplier_in_transaction(
                self.db, self.row.id,
                SupplierVersionedUpdate(version=1, name="Changed"),
                foreign_actor,
            ),
            lambda: service.archive_supplier_in_transaction(
                self.db, self.row.id,
                SupplierArchive(version=1),
                foreign_actor,
            ),
        )

        for operation in operations:
            with self.assertRaises(HTTPException) as error:
                operation()

            self.assertEqual(error.exception.status_code, 404)

    def test_permission_denials(self):
        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        operations = (
            ("suppliers.read", lambda: service.get_supplier_profile(
                self.db, self.actor, self.row.id
            )),
            ("suppliers.update", lambda: self.update(name="Changed")),
            ("suppliers.archive", lambda: self.archive()),
        )

        for permission, operation in operations:
            with self.assertRaises(HTTPException) as error:
                operation()

            self.assertEqual(error.exception.status_code, 403)
            self.authorization.assert_called_with(
                self.db, self.actor, permission
            )

    def test_version_required_and_strict(self):
        for fields in (
            {},
            {"version": 0},
            {"version": "1"},
            {"version": True},
        ):
            with self.assertRaises(ValidationError):
                SupplierVersionedUpdate(**fields)

            with self.assertRaises(ValidationError):
                SupplierArchive(**fields)



    def reactivate(self, version=2):
        return service.reactivate_supplier_in_transaction(
            self.db,
            self.row.id,
            SupplierReactivate(version=version),
            self.actor,
        )

    def test_reactivation_preserves_identity(self):
        supplier_id = self.row.id
        supplier_code = self.row.supplier_code

        self.archive()
        result = self.reactivate()

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 3)
        self.assertEqual(result["id"], supplier_id)
        self.assertEqual(result["supplier_code"], supplier_code)
        self.assertEqual(result["name"], "Synthetic Supplier")
        self.assertEqual(result["phone"], "03001234567")
        self.assertNotIn("cnic", result)
        self.assertEqual(result["cnic_masked"], "*********8901")

    def test_reactivation_requires_dedicated_permission(self):
        self.archive()
        self.authorization.reset_mock()

        self.reactivate()

        self.authorization.assert_called_once_with(
            self.db, self.actor, "suppliers.reactivate"
        )

    def test_reactivation_permission_denied(self):
        self.archive()

        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        with self.assertRaises(HTTPException) as error:
            self.reactivate()

        self.assertEqual(error.exception.status_code, 403)
        self.assertEqual(self.row.status, "archived")
        self.assertEqual(self.row.version, 2)

    def test_stale_reactivation_rejected(self):
        self.archive()

        with self.assertRaises(HTTPException) as error:
            self.reactivate(version=1)

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.status, "archived")
        self.assertEqual(self.row.version, 2)

    def test_active_reactivation_is_noop(self):
        result = self.reactivate(version=1)

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 1)

    def test_repeated_reactivation_preserves_version(self):
        self.archive()
        self.reactivate()

        result = self.reactivate(version=3)

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 3)

    def test_repeated_stale_reactivation_rejected(self):
        self.archive()
        self.reactivate()

        with self.assertRaises(HTTPException) as error:
            self.reactivate(version=2)

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.row.version, 3)

    def test_cross_tenant_reactivation_denied(self):
        self.archive()

        foreign_actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        with self.assertRaises(HTTPException) as error:
            service.reactivate_supplier_in_transaction(
                self.db,
                self.row.id,
                SupplierReactivate(version=2),
                foreign_actor,
            )

        self.assertEqual(error.exception.status_code, 404)
        self.assertEqual(self.row.status, "archived")

    def test_reactivation_preserves_archived_category(self):
        category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Historical category",
            status="active",
        )

        self.db.add(category)
        self.db.flush()

        self.update(category_id=category.id)
        self.archive(version=2)

        category.status = "archived"
        self.db.flush()

        result = self.reactivate(version=3)

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["version"], 4)
        self.assertEqual(result["category_id"], category.id)
        self.assertEqual(category.status, "archived")

    def test_reactivated_supplier_can_be_updated(self):
        self.archive()
        self.reactivate()

        result = self.update(
            version=3, name="Reactivated Supplier"
        )

        self.assertEqual(result["version"], 4)
        self.assertEqual(result["name"], "Reactivated Supplier")

    def test_reactivation_version_validation(self):
        invalid = (
            {},
            {"version": 0},
            {"version": -1},
            {"version": "2"},
            {"version": True},
            {"version": 2.5},
            {"version": None},
            {"version": 2147483648},
        )

        for fields in invalid:
            with self.subTest(fields=fields):
                with self.assertRaises(ValidationError):
                    SupplierReactivate(**fields)

    def test_reactivation_rejects_extra_fields(self):
        for fields in (
            {"status": "active"},
            {"supplier_code": "SUP-999999"},
            {"business_id": str(uuid4())},
            {"name": "Unauthorized change"},
        ):
            with self.subTest(fields=fields):
                with self.assertRaises(ValidationError):
                    SupplierReactivate(version=2, **fields)


    def test_reactivation_overflow_leaves_archived_record_unchanged(self):
        self.row.status = "archived"
        self.row.version = 2147483647
        self.db.commit()
        code = self.row.supplier_code
        with self.assertRaises(HTTPException) as error:
            self.reactivate(version=2147483647)
        self.assertEqual(error.exception.status_code, 409)
        self.db.rollback()
        self.db.refresh(self.row)
        self.assertEqual((self.row.status, self.row.version, self.row.supplier_code),
                         ("archived", 2147483647, code))

    def test_reactivation_transaction_failure_rolls_back_transition(self):
        self.archive()
        self.db.commit()
        code = self.row.supplier_code
        with patch.object(service, "serialize_supplier_list_item", side_effect=RuntimeError("synthetic failure")):
            with self.assertRaises(RuntimeError):
                self.reactivate()
        self.db.rollback()
        self.db.refresh(self.row)
        self.assertEqual((self.row.status, self.row.version, self.row.supplier_code),
                         ("archived", 2, code))

    def test_reactivation_wrapper_rolls_back_failed_commit(self):
        from unittest.mock import MagicMock
        db = MagicMock()
        db.commit.side_effect = RuntimeError("synthetic commit failure")
        with patch.object(service, "tenant_session", return_value=db), patch.object(
            service, "reactivate_supplier_in_transaction", return_value={"status": "active"}
        ):
            with self.assertRaises(RuntimeError):
                service.reactivate_supplier(self.row.id, SupplierReactivate(version=2), self.actor)
        db.rollback.assert_called_once()
        db.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
