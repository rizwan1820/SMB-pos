from tests.m1.sqlite_supplier_codes import install_supplier_codes
from tests.m1.sqlite_supplier_audit import install_supplier_audit
import unittest
from types import SimpleNamespace
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.models.master_data_request import MasterDataRequest
from app.schemas.supplier import (
    SupplierCreate,
    SupplierRegistrationResponse,
)
from app.services.supplier_service import (
    create_supplier_in_transaction,
)
from app.services.master_data_request_service import (
    request_fingerprint,
    reserve_request,
    complete_request,
)


class SupplierRegistrationTests(unittest.TestCase):

    def setUp(self):
        from unittest.mock import patch

        self.enterContext(patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ))

        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(install_supplier_codes(self.engine))
        install_supplier_audit(self, self.engine)

        for model in (
            SupplierCategory,
            Supplier,
            MasterDataRequest,
        ):
            model.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.actor = SimpleNamespace(
            id=uuid4(),
            business_id=uuid4(),
        )

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def register(self, **fields):
        return create_supplier_in_transaction(
            self.db,
            SupplierCreate(**fields),
            self.actor,
        )

    def test_name_only_registration(self):
        row, warnings = self.register(name="Supplier A")
        self.assertEqual(row.name, "Supplier A")
        self.assertEqual(row.country, "PK")
        self.assertEqual(row.status, "active")
        self.assertEqual(row.version, 1)
        self.assertIsNone(row.phone)
        self.assertEqual(warnings, [])

    def test_blank_name_rejected(self):
        with self.assertRaises(ValidationError):
            SupplierCreate(name="   ")

    def test_optional_fields_persist(self):
        row, _ = self.register(
            name=" Supplier B ",
            phone="03000000000",
            alternative_phone="03100000000",
            ntn="0012345",
            cnic="0012345678901",
            city="Lahore",
            province="Punjab",
            payment_terms="30 days",
        )

        self.assertEqual(row.name, "Supplier B")
        self.assertEqual(row.ntn, "0012345")
        self.assertEqual(row.cnic, "0012345678901")
        self.assertEqual(row.alternative_phone, "03100000000")
        self.assertEqual(row.city, "Lahore")
        self.assertEqual(row.payment_terms, "30 days")

    def test_duplicate_name_warning(self):
        self.register(name="Supplier C")
        row, warnings = self.register(name=" supplier c ")

        self.assertIsNotNone(row.id)
        self.assertEqual(len(warnings), 1)
        self.assertEqual(
            warnings[0]["code"], "duplicate_name"
        )

    def test_active_category_assignment(self):
        category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Hardware",
            status="active",
        )
        self.db.add(category)
        self.db.flush()

        row, _ = self.register(
            name="Supplier D",
            category_id=category.id,
        )

        self.assertEqual(row.category_id, category.id)

    def test_archived_category_rejected(self):
        category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Archived category",
            status="archived",
        )
        self.db.add(category)
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.register(
                name="Supplier E",
                category_id=category.id,
            )

        self.assertEqual(error.exception.status_code, 422)

    def test_foreign_category_rejected(self):
        category = SupplierCategory(
            business_id=uuid4(),
            name="Foreign category",
            status="active",
        )
        self.db.add(category)
        self.db.flush()

        with self.assertRaises(HTTPException) as error:
            self.register(
                name="Supplier F",
                category_id=category.id,
            )

        self.assertEqual(error.exception.status_code, 422)

    def test_registration_response_excludes_tax_ids(self):
        row, _ = self.register(
            name="Supplier G",
            cnic="0012345678901",
            ntn="0012345",
            strn="0098765",
        )

        response = SupplierRegistrationResponse.model_validate(
            row
        ).model_dump()

        self.assertEqual(
            set(response),
            {"id", "supplier_code", "status", "version", "warnings"},
        )
        self.assertEqual(response["supplier_code"], row.supplier_code)
        self.assertRegex(response["supplier_code"], r"^SUP-[0-9]{6,19}$")

    def test_idempotency_replay(self):
        key = uuid4()
        operation = "supplier_create"
        fingerprint = request_fingerprint(
            SupplierCreate(name="Supplier H")
        )

        self.assertIsNone(reserve_request(
            self.db, self.actor, operation, key, fingerprint
        ))

        result = {"id": str(uuid4())}

        complete_request(
            self.db, self.actor, operation, key, result
        )
        self.db.commit()

        self.assertEqual(
            reserve_request(
                self.db, self.actor, operation, key, fingerprint
            ),
            result,
        )

    def test_changed_payload_conflict(self):
        key = uuid4()
        operation = "supplier_create"

        first = request_fingerprint(
            SupplierCreate(name="Original")
        )
        second = request_fingerprint(
            SupplierCreate(name="Changed")
        )

        reserve_request(
            self.db, self.actor, operation, key, first
        )
        complete_request(
            self.db, self.actor, operation, key, {"ok": True}
        )
        self.db.commit()

        with self.assertRaises(HTTPException) as error:
            reserve_request(
                self.db, self.actor, operation, key, second
            )

        self.assertEqual(error.exception.status_code, 409)

    def test_rollback_removes_reservation_and_supplier(self):
        key = uuid4()
        payload = SupplierCreate(name="Rollback supplier")

        reserve_request(
            self.db,
            self.actor,
            "supplier_create",
            key,
            request_fingerprint(payload),
        )

        create_supplier_in_transaction(
            self.db, payload, self.actor
        )

        self.db.rollback()

        for model in (Supplier, MasterDataRequest):
            count = self.db.scalar(
                select(func.count()).select_from(model)
            )
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
