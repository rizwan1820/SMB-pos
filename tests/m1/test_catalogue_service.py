import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.schemas.catalogue import CatalogueCreate, CatalogueUpdate
from app.services import catalogue_service as service
from app.services import category_service


class CatalogueValidationTests(unittest.TestCase):
    def test_normalize_name(self):
        self.assertEqual(
            CatalogueCreate(name="  Brand  ").name,
            "Brand",
        )

    def test_blank_name(self):
        for value in ("", " ", chr(9), chr(10)):
            with self.assertRaises(ValidationError):
                CatalogueCreate(name=value)

    def test_name_length(self):
        with self.assertRaises(ValidationError):
            CatalogueCreate(name="a" * 101)

    def test_reject_tenant_override(self):
        with self.assertRaises(ValidationError):
            CatalogueCreate(
                name="Test", business_id=str(uuid4())
            )

    def test_reject_status_override(self):
        with self.assertRaises(ValidationError):
            CatalogueUpdate(name="Test", status="active")

    def test_resource_allowlist(self):
        self.assertEqual(
            set(service.MODELS),
            {"brands", "units", "sizes", "colours"},
        )

        with self.assertRaises(HTTPException) as error:
            service.catalogue_model("users")

        self.assertEqual(error.exception.status_code, 404)


class CatalogueMutationTests(unittest.TestCase):
    def setUp(self):
        self.actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )
        self.db = MagicMock()

    def test_create_all_resources(self):
        for resource in service.MODELS:
            self.db.reset_mock()

            with (
                patch.object(
                    service, "tenant_session",
                    return_value=self.db,
                ),
                patch.object(
                    service, "authorize_product_mutation"
                ) as authorize,
            ):
                result = service.create_attribute(
                    resource,
                    CatalogueCreate(name="Test"),
                    self.actor,
                )

                authorize.assert_called_once_with(
                    self.db, self.actor, "products.create"
                )

                row = self.db.add.call_args.args[0]

                self.assertEqual(
                    row.business_id, self.actor.business_id
                )
                self.assertEqual(result["name"], "Test")
                self.db.commit.assert_called_once()
                self.db.close.assert_called_once()

    def test_create_denied(self):
        with (
            patch.object(
                service, "tenant_session",
                return_value=self.db,
            ),
            patch.object(
                service, "authorize_product_mutation",
                side_effect=HTTPException(403, "Denied"),
            ),
        ):
            with self.assertRaises(HTTPException):
                service.create_attribute(
                    "brands",
                    CatalogueCreate(name="Test"),
                    self.actor,
                )

        self.db.add.assert_not_called()
        self.db.commit.assert_not_called()
        self.db.close.assert_called_once()

    def test_update_denied(self):
        with (
            patch.object(
                service, "tenant_session",
                return_value=self.db,
            ),
            patch.object(
                service, "authorize_product_mutation",
                side_effect=HTTPException(403, "Denied"),
            ),
        ):
            with self.assertRaises(HTTPException):
                service.mutate_attribute(
                    "brands", uuid4(), self.actor,
                    payload=CatalogueUpdate(name="New"),
                )

        self.db.query.assert_not_called()
        self.db.commit.assert_not_called()

    def test_missing_attribute(self):
        self.db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = None

        with (
            patch.object(
                service, "tenant_session",
                return_value=self.db,
            ),
            patch.object(
                service, "authorize_product_mutation"
            ) as authorize,
        ):
            with self.assertRaises(HTTPException) as error:
                service.mutate_attribute(
                    "brands", uuid4(), self.actor,
                    archive=True,
                )

            authorize.assert_called_once_with(
                self.db, self.actor, "products.update"
            )

        self.assertEqual(error.exception.status_code, 404)
        self.db.commit.assert_not_called()

    def test_archive_preserves_row(self):
        row = SimpleNamespace(
            id=uuid4(), name="Test", status="active",
            created_at=None, updated_at=None,
        )

        self.db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = row

        with (
            patch.object(
                service, "tenant_session",
                return_value=self.db,
            ),
            patch.object(
                service, "authorize_product_mutation"
            ),
        ):
            result = service.mutate_attribute(
                "brands", row.id, self.actor,
                archive=True,
            )

        self.assertEqual(result["status"], "archived")
        self.db.delete.assert_not_called()
        self.db.commit.assert_called_once()

    def test_duplicate_name_rolls_back(self):
        original = Exception("duplicate")
        original.sqlstate = "23505"
        original.diag = SimpleNamespace(
            constraint_name="uq_brands_business_name"
        )

        self.db.flush.side_effect = IntegrityError(
            "insert", {}, original
        )

        with (
            patch.object(
                service, "tenant_session",
                return_value=self.db,
            ),
            patch.object(
                service, "authorize_product_mutation"
            ),
        ):
            with self.assertRaises(HTTPException) as error:
                service.create_attribute(
                    "brands",
                    CatalogueCreate(name="Duplicate"),
                    self.actor,
                )

        self.assertEqual(error.exception.status_code, 409)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()

    def test_category_mutations_require_permission(self):
        operations = (
            (
                category_service.create_category,
                (CatalogueCreate(name="Test"), self.actor),
                "products.create",
            ),
            (
                category_service.update_category,
                (
                    uuid4(),
                    CatalogueUpdate(name="Test"),
                    self.actor,
                ),
                "products.update",
            ),
            (
                category_service.archive_category,
                (uuid4(), self.actor),
                "products.update",
            ),
        )

        for operation, args, permission in operations:
            with (
                patch.object(
                    category_service, "tenant_session",
                    return_value=self.db,
                ),
                patch.object(
                    category_service,
                    "authorize_product_mutation",
                    side_effect=HTTPException(403, "Denied"),
                ) as authorize,
            ):
                with self.assertRaises(HTTPException):
                    operation(*args)

                authorize.assert_called_once_with(
                    self.db, self.actor, permission
                )

        self.db.commit.assert_not_called()
