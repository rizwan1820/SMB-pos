import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.models.master_data_request import MasterDataRequest
from app.schemas.supplier import (
    SupplierCreate,
    SupplierVersionedUpdate,
    SupplierArchive,
    SupplierReactivate,
    SupplierCategoryCreate,
    SupplierCategoryUpdate,
)
from app.services import supplier_service as suppliers
from app.services import supplier_category_service as categories
from tests.m1.sqlite_supplier_codes import install_supplier_codes
from tests.m1.sqlite_supplier_audit import (
    install_supplier_audit,
    read_supplier_audit,
)


class SupplierAuditTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(self.engine.dispose)
        self.addCleanup(install_supplier_codes(self.engine))
        install_supplier_audit(self, self.engine)

        for model in (
            SupplierCategory, Supplier, MasterDataRequest
        ):
            model.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.addCleanup(self.db.close)

        self.actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        self.authorization = self.enterContext(
            patch.object(suppliers, "authorize_product_mutation")
        )
        self.enterContext(
            patch.object(categories, "authorize_product_mutation")
        )
        self.enterContext(patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ))

    def events(self):
        return read_supplier_audit(self.db)

    def create_supplier(self, **fields):
        row, _ = suppliers.create_supplier_in_transaction(
            self.db, SupplierCreate(**fields), self.actor
        )
        return row

    def create_category(self, key=None):
        return categories.create_category_in_transaction(
            self.db,
            SupplierCategoryCreate(name="Hardware"),
            self.actor,
            key or uuid4(),
        )

    def test_inactive_supplier_reactivation_audit(self):
        row = self.create_supplier(name="Historical inactive supplier")
        row.status = "inactive"
        self.db.flush()
        original_code = row.supplier_code

        suppliers.reactivate_supplier_in_transaction(
            self.db, row.id,
            SupplierReactivate(version=1), self.actor,
        )

        self.db.commit()
        events = self.events()

        self.assertEqual(len(events), 2)
        event = events[-1]

        self.assertEqual(event["action"], "supplier.reactivated")
        self.assertEqual(event["target_id"], str(row.id))
        self.assertEqual(event["business_id"], str(self.actor.business_id))
        self.assertEqual(event["actor_id"], str(self.actor.id))
        self.assertEqual(event["details"]["previous_status"], "inactive")
        self.assertEqual(event["details"]["status"], "active")
        self.assertEqual(event["details"]["version"], 2)
        self.assertEqual(row.supplier_code, original_code)

    def test_inactive_supplier_archive_audit(self):
        row = self.create_supplier(name="Historical inactive supplier")
        row.status = "inactive"
        self.db.flush()
        original_code = row.supplier_code

        suppliers.archive_supplier_in_transaction(
            self.db, row.id,
            SupplierArchive(version=1), self.actor,
        )

        self.db.commit()
        events = self.events()

        self.assertEqual(len(events), 2)
        event = events[-1]

        self.assertEqual(event["action"], "supplier.archived")
        self.assertEqual(event["target_id"], str(row.id))
        self.assertEqual(event["details"]["status"], "archived")
        self.assertEqual(event["details"]["version"], 2)
        self.assertEqual(row.supplier_code, original_code)

    def test_all_seven_events(self):
        category = self.create_category()

        row = self.create_supplier(
            name="Synthetic supplier",
            category_id=category.id,
        )

        suppliers.update_supplier_in_transaction(
            self.db, row.id,
            SupplierVersionedUpdate(version=1, name="Updated supplier"),
            self.actor,
        )

        suppliers.archive_supplier_in_transaction(
            self.db, row.id,
            SupplierArchive(version=2), self.actor,
        )

        suppliers.reactivate_supplier_in_transaction(
            self.db, row.id,
            SupplierReactivate(version=3), self.actor,
        )

        categories.mutate_category_in_transaction(
            self.db, category.id,
            SupplierCategoryUpdate(version=1, name="Electrical"),
            self.actor,
        )

        categories.mutate_category_in_transaction(
            self.db, category.id,
            SupplierArchive(version=2),
            self.actor, archive=True,
        )

        self.db.commit()

        events = self.events()

        self.assertEqual(
            [event["action"] for event in events],
            [
                "supplier_category.created",
                "supplier.created",
                "supplier.updated",
                "supplier.archived",
                "supplier.reactivated",
                "supplier_category.updated",
                "supplier_category.archived",
            ],
        )

        for event in events:
            self.assertEqual(
                event["business_id"], str(self.actor.business_id)
            )
            self.assertEqual(
                event["actor_id"], str(self.actor.id)
            )

        for index in (1, 2, 3, 4):
            self.assertEqual(
                events[index]["target_id"], str(row.id)
            )

        for index in (0, 5, 6):
            self.assertEqual(
                events[index]["target_id"], str(category.id)
            )

        self.assertEqual(events[2]["details"]["version"], 2)
        self.assertEqual(events[3]["details"]["status"], "archived")
        self.assertEqual(events[4]["details"]["status"], "active")

    def test_sensitive_values_excluded(self):
        row = self.create_supplier(
            name="Private supplier name",
            phone="03001234567",
            cnic="0012345678901",
            ntn="0012345",
            strn="0098765",
            email="private@example.com",
            address="Private address",
        )

        suppliers.update_supplier_in_transaction(
            self.db, row.id,
            SupplierVersionedUpdate(
                version=1,
                phone="03101234567",
                notes="Confidential notes",
            ),
            self.actor,
        )

        events = self.events()

        self.assertEqual(
            set(events[0]["details"]),
            {"supplier_code", "version", "status", "category_id"},
        )

        self.assertEqual(
            events[1]["details"],
            {
                "changed_fields": ["notes", "phone"],
                "previous_version": 1,
                "version": 2,
            },
        )

    def test_rollback_removes_audit_and_supplier(self):
        self.create_supplier(name="Rollback supplier")
        self.assertEqual(len(self.events()), 1)

        self.db.rollback()

        self.assertEqual(self.events(), [])
        self.assertEqual(
            self.db.scalar(select(func.count()).select_from(Supplier)),
            0,
        )

    def test_category_rollback_is_atomic(self):
        self.create_category()
        self.assertEqual(len(self.events()), 1)

        self.db.rollback()

        self.assertEqual(self.events(), [])

        for model in (SupplierCategory, MasterDataRequest):
            self.assertEqual(
                self.db.scalar(select(func.count()).select_from(model)),
                0,
            )

    def test_category_replay_has_one_audit_event(self):
        key = uuid4()
        first = self.create_category(key)
        self.db.commit()

        second = self.create_category(key)

        self.assertEqual(first.id, second.id)
        self.assertEqual(len(self.events()), 1)

    def test_noop_supplier_update_has_no_extra_event(self):
        row = self.create_supplier(name="Unchanged supplier")

        suppliers.update_supplier_in_transaction(
            self.db, row.id,
            SupplierVersionedUpdate(version=1, name="Unchanged supplier"),
            self.actor,
        )

        self.assertEqual(len(self.events()), 1)
        self.assertEqual(row.version, 1)

    def test_stale_update_has_no_extra_event(self):
        row = self.create_supplier(name="Original supplier")

        with self.assertRaises(HTTPException) as error:
            suppliers.update_supplier_in_transaction(
                self.db, row.id,
                SupplierVersionedUpdate(version=2, name="Rejected"),
                self.actor,
            )

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(len(self.events()), 1)

    def test_permission_denial_has_no_extra_event(self):
        row = self.create_supplier(name="Protected supplier")

        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        with self.assertRaises(HTTPException) as error:
            suppliers.archive_supplier_in_transaction(
                self.db, row.id,
                SupplierArchive(version=1), self.actor,
            )

        self.assertEqual(error.exception.status_code, 403)
        self.assertEqual(len(self.events()), 1)
        self.assertEqual(row.status, "active")


    def test_supplier_registration_replay_has_one_event(self):
        key = uuid4()
        payload = SupplierCreate(name="Replay supplier")

        with patch.object(
            suppliers, "tenant_session",
            side_effect=lambda actor: Session(self.engine),
        ):
            first = suppliers.create_supplier(
                payload, self.actor, key
            )
            second = suppliers.create_supplier(
                payload, self.actor, key
            )

        self.assertEqual(first.id, second.id)
        self.assertEqual(first.supplier_code, second.supplier_code)
        self.assertEqual(len(self.events()), 1)
        self.assertEqual(
            self.db.scalar(select(func.count()).select_from(Supplier)),
            1,
        )
        self.assertEqual(
            self.db.scalar(
                select(func.count()).select_from(MasterDataRequest)
            ),
            1,
        )

    def test_supplier_audit_failure_rolls_back_registration(self):
        key = uuid4()
        payload = SupplierCreate(name="Failed audit supplier")

        with patch.object(
            suppliers, "tenant_session",
            side_effect=lambda actor: Session(self.engine),
        ), patch.object(
            suppliers, "audit_admin",
            side_effect=RuntimeError("Synthetic audit failure"),
        ):
            with self.assertRaisesRegex(
                RuntimeError, "Synthetic audit failure"
            ):
                suppliers.create_supplier(
                    payload, self.actor, key
                )

        self.assertEqual(self.events(), [])

        for model in (Supplier, MasterDataRequest):
            self.assertEqual(
                self.db.scalar(select(func.count()).select_from(model)),
                0,
            )

    def test_repeated_supplier_status_has_no_extra_event(self):
        row = self.create_supplier(name="Lifecycle supplier")

        suppliers.archive_supplier_in_transaction(
            self.db, row.id,
            SupplierArchive(version=1), self.actor,
        )

        suppliers.archive_supplier_in_transaction(
            self.db, row.id,
            SupplierArchive(version=2), self.actor,
        )

        self.assertEqual(row.version, 2)
        self.assertEqual(len(self.events()), 2)

        suppliers.reactivate_supplier_in_transaction(
            self.db, row.id,
            SupplierReactivate(version=2), self.actor,
        )

        suppliers.reactivate_supplier_in_transaction(
            self.db, row.id,
            SupplierReactivate(version=3), self.actor,
        )

        self.assertEqual(row.version, 3)
        self.assertEqual(len(self.events()), 3)

    def test_category_noop_and_repeated_archive(self):
        row = self.create_category()

        categories.mutate_category_in_transaction(
            self.db, row.id,
            SupplierCategoryUpdate(version=1, name="Hardware"),
            self.actor,
        )

        self.assertEqual(len(self.events()), 1)

        categories.mutate_category_in_transaction(
            self.db, row.id,
            SupplierArchive(version=1),
            self.actor, archive=True,
        )

        categories.mutate_category_in_transaction(
            self.db, row.id,
            SupplierArchive(version=2),
            self.actor, archive=True,
        )

        self.assertEqual(len(self.events()), 2)


if __name__ == "__main__":
    unittest.main()
