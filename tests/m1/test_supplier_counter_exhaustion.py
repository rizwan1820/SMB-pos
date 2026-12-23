from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.exc import DBAPIError

from app.schemas.supplier import SupplierCreate
from app.services import supplier_service


class SupplierCounterExhaustionTests(TestCase):

    def verify_failure(self, state, message, expected_conflict):
        db = Mock()
        actor = Mock()
        key = uuid4()
        payload = SupplierCreate(name="Synthetic exhaustion test")

        original = Exception(message)
        original.sqlstate = state
        original.diag = SimpleNamespace(message_primary=message)

        failure = DBAPIError(
            None, None, original, hide_parameters=True
        )

        with (
            patch.object(
                supplier_service, "tenant_session",
                return_value=db
            ),
            patch.object(
                supplier_service, "authorize_product_mutation"
            ),
            patch(
                "app.services.master_data_request_service.request_fingerprint"
            ),
            patch(
                "app.services.master_data_request_service.reserve_request",
                return_value=None
            ) as reserve,
            patch(
                "app.services.master_data_request_service.complete_request"
            ) as complete,
            patch.object(
                supplier_service, "create_supplier_in_transaction",
                side_effect=failure
            ),
        ):
            if expected_conflict:
                with self.assertRaises(HTTPException) as caught:
                    supplier_service.create_supplier(payload, actor, key)

                self.assertEqual(caught.exception.status_code, 409)
                self.assertEqual(
                    caught.exception.detail,
                    "Supplier code sequence exhausted"
                )
            else:
                with self.assertRaises(DBAPIError) as caught:
                    supplier_service.create_supplier(payload, actor, key)

                self.assertIs(caught.exception, failure)

            reserve.assert_called_once()
            complete.assert_not_called()
            db.rollback.assert_called_once()
            db.commit.assert_not_called()
            db.close.assert_called_once()

    def test_exhaustion_returns_conflict_and_rolls_back(self):
        self.verify_failure(
            "22003", "Supplier code sequence exhausted", True
        )

    def test_unrelated_numeric_overflow_is_not_reclassified(self):
        self.verify_failure(
            "22003", "Numeric value out of range", False
        )

    def test_unrelated_database_error_is_not_reclassified(self):
        self.verify_failure(
            "08006", "Connection failure", False
        )

    def test_message_without_matching_sqlstate_is_not_reclassified(self):
        self.verify_failure(
            "XX000", "Supplier code sequence exhausted", False
        )
