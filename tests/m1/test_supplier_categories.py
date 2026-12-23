from tests.m1.sqlite_supplier_codes import install_supplier_codes
from tests.m1.sqlite_supplier_audit import install_supplier_audit
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.models.master_data_request import MasterDataRequest
from app.schemas.supplier import (
    SupplierCategoryCreate,
    SupplierCategoryUpdate,
    SupplierArchive,
    SupplierCreate,
)
from app.services import supplier_category_service as service
from app.services.supplier_service import create_supplier_in_transaction


class SupplierCategoryTests(unittest.TestCase):

    def setUp(self):
        from unittest.mock import patch

        self.enterContext(patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ))

        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(install_supplier_codes(self.engine))
        install_supplier_audit(self, self.engine)
        self.addCleanup(self.engine.dispose)

        for model in (
            SupplierCategory, Supplier, MasterDataRequest,
        ):
            model.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.addCleanup(self.db.close)

        self.actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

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

    def create(self, name="Hardware", key=None, actor=None):
        return service.create_category_in_transaction(
            self.db,
            SupplierCategoryCreate(name=name),
            actor or self.actor,
            key or uuid4(),
        )

    def update(self, category_id, version=1, **fields):
        return service.mutate_category_in_transaction(
            self.db,
            category_id,
            SupplierCategoryUpdate(version=version, **fields),
            self.actor,
        )

    def archive(self, category_id, version=1):
        return service.mutate_category_in_transaction(
            self.db,
            category_id,
            SupplierArchive(version=version),
            self.actor,
            archive=True,
        )

    def count(self, model):
        return self.db.scalar(
            select(func.count()).select_from(model)
        )

    def test_profile_active_category(self):
        row = self.create("Hardware")

        result = service.get_category_profile(
            self.db, self.actor, row.id
        )

        self.assertEqual(result["id"], row.id)
        self.assertEqual(result["name"], "Hardware")
        self.assertEqual(result["status"], "active")
        self.authorization.assert_called_with(
            self.db, self.actor, "suppliers.read"
        )

    def test_profile_archived_category(self):
        row = self.create()
        self.archive(row.id)

        result = service.get_category_profile(
            self.db, self.actor, row.id
        )

        self.assertEqual(result["status"], "archived")
        self.assertEqual(result["version"], 2)

    def test_profile_foreign_category_denied(self):
        other = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        row = self.create(actor=other)

        with self.assertRaises(HTTPException) as error:
            service.get_category_profile(
                self.db, self.actor, row.id
            )

        self.assertEqual(error.exception.status_code, 404)

    def test_profile_missing_category(self):
        with self.assertRaises(HTTPException) as error:
            service.get_category_profile(
                self.db, self.actor, uuid4()
            )

        self.assertEqual(error.exception.status_code, 404)

    def test_profile_permission_denied_before_query(self):
        row = self.create()

        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        with patch.object(self.db, "query") as query:
            with self.assertRaises(HTTPException) as error:
                service.get_category_profile(
                    self.db, self.actor, row.id
                )

            query.assert_not_called()

        self.assertEqual(error.exception.status_code, 403)
        self.authorization.assert_called_with(
            self.db, self.actor, "suppliers.read"
        )

    def test_creation(self):
        result = self.create(" Hardware ")

        self.assertEqual(result.name, "Hardware")
        self.assertEqual(result.status, "active")
        self.assertEqual(result.version, 1)

        self.authorization.assert_called_with(
            self.db, self.actor, "suppliers.category.manage"
        )

    def test_invalid_names(self):
        for name in ("", "   ", "x" * 101):
            with self.assertRaises(ValidationError):
                SupplierCategoryCreate(name=name)

    def test_idempotent_replay(self):
        key = uuid4()
        first = self.create(key=key)
        self.db.commit()

        second = self.create(key=key)

        self.assertEqual(first, second)
        self.assertEqual(self.count(SupplierCategory), 1)
        self.assertEqual(self.count(MasterDataRequest), 1)

    def test_changed_payload_conflict(self):
        key = uuid4()
        self.create(key=key)
        self.db.commit()

        with self.assertRaises(HTTPException) as error:
            self.create("Electrical", key=key)

        self.assertEqual(error.exception.status_code, 409)

    def test_duplicate_normalized_name(self):
        self.create()
        self.db.commit()

        with self.assertRaises(IntegrityError) as error:
            self.create(" hardware ")

        self.db.rollback()

        with self.assertRaises(HTTPException) as response:
            service.raise_category_integrity_error(error.exception)

        self.assertEqual(response.exception.status_code, 409)
        self.assertEqual(self.count(SupplierCategory), 1)
        self.assertEqual(self.count(MasterDataRequest), 1)

    def test_same_name_different_tenants(self):
        self.create()

        other = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        self.create(actor=other)

        self.assertEqual(self.count(SupplierCategory), 2)

    def test_rollback_is_atomic(self):
        self.create()
        self.db.rollback()

        self.assertEqual(self.count(SupplierCategory), 0)
        self.assertEqual(self.count(MasterDataRequest), 0)

    def test_listing_tenant_isolation(self):
        own = self.create()

        other = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        self.create("Foreign category", actor=other)

        page = service.list_categories(self.db, self.actor)

        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"][0]["id"], own.id)

        self.authorization.assert_called_with(
            self.db, self.actor, "suppliers.read"
        )

    def test_listing_search_and_pagination(self):
        self.create("Hardware")
        self.create("Electrical")
        self.create("Heavy Hardware")

        page = service.list_categories(
            self.db, self.actor,
            search="hardware", limit=1, offset=1,
        )

        self.assertEqual(page["total"], 2)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(
            page["items"][0]["name"], "Heavy Hardware"
        )

    def test_literal_wildcard_search(self):
        self.create("100% Hardware")
        self.create("General Hardware")

        page = service.list_categories(
            self.db, self.actor, search="%"
        )

        self.assertEqual(page["total"], 1)
        self.assertEqual(
            page["items"][0]["name"], "100% Hardware"
        )

    def test_status_filter(self):
        row = self.create()
        self.archive(row.id)

        page = service.list_categories(
            self.db, self.actor, status="active"
        )

        self.assertEqual(page["total"], 0)

        page = service.list_categories(
            self.db, self.actor, status="archived"
        )

        self.assertEqual(page["total"], 1)

    def test_update_increments_version(self):
        row = self.create()
        result = self.update(row.id, name="Electrical")

        self.assertEqual(result["name"], "Electrical")
        self.assertEqual(result["version"], 2)

    def test_noop_preserves_version(self):
        row = self.create()
        result = self.update(row.id, name="Hardware")

        self.assertEqual(result["version"], 1)

    def test_stale_update_rejected(self):
        row = self.create()
        self.update(row.id, name="Electrical")

        with self.assertRaises(HTTPException) as error:
            self.update(row.id, name="Changed")

        self.assertEqual(error.exception.status_code, 409)

    def test_archive_preserves_supplier_relationship(self):
        category = self.create()

        supplier, _ = create_supplier_in_transaction(
            self.db,
            SupplierCreate(
                name="Synthetic Supplier",
                category_id=category.id,
            ),
            self.actor,
        )

        result = self.archive(category.id)

        self.assertEqual(result["status"], "archived")
        self.assertEqual(result["version"], 2)
        self.assertEqual(supplier.category_id, category.id)

        with self.assertRaises(HTTPException) as error:
            create_supplier_in_transaction(
                self.db,
                SupplierCreate(
                    name="New Supplier",
                    category_id=category.id,
                ),
                self.actor,
            )

        self.assertEqual(error.exception.status_code, 422)

    def test_stale_archive_rejected(self):
        row = self.create()
        self.update(row.id, name="Electrical")

        with self.assertRaises(HTTPException) as error:
            self.archive(row.id)

        self.assertEqual(error.exception.status_code, 409)

    def test_repeated_archive_preserves_version(self):
        row = self.create()
        self.archive(row.id)

        result = self.archive(row.id, version=2)

        self.assertEqual(result["version"], 2)

    def test_archived_category_cannot_be_edited(self):
        row = self.create()
        self.archive(row.id)

        with self.assertRaises(HTTPException) as error:
            self.update(row.id, version=2, name="Changed")

        self.assertEqual(error.exception.status_code, 409)

    def test_status_cannot_be_updated_directly(self):
        row = self.create()

        with self.assertRaises(HTTPException) as error:
            self.update(row.id, status="archived")

        self.assertEqual(error.exception.status_code, 422)

    def test_cross_tenant_mutations_denied(self):
        other = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        row = self.create(actor=other)

        for operation in (
            lambda: self.update(row.id, name="Changed"),
            lambda: self.archive(row.id),
        ):
            with self.assertRaises(HTTPException) as error:
                operation()

            self.assertEqual(error.exception.status_code, 404)

    def test_permission_denials(self):
        row = self.create()

        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        operations = (
            ("suppliers.read", lambda: service.list_categories(
                self.db, self.actor
            )),
            ("suppliers.category.manage", lambda: self.create(
                "Denied"
            )),
            ("suppliers.category.manage", lambda: self.update(
                row.id, name="Changed"
            )),
            ("suppliers.category.manage", lambda: self.archive(
                row.id
            )),
        )

        for permission, operation in operations:
            with self.assertRaises(HTTPException) as error:
                operation()

            self.assertEqual(error.exception.status_code, 403)
            self.authorization.assert_called_with(
                self.db, self.actor, permission
            )


if __name__ == "__main__":
    unittest.main()
