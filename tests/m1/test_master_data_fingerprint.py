import hashlib
import hmac
import json
import unittest

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models.master_data_request import MasterDataRequest
from app.schemas.supplier import SupplierCreate
from app.services import master_data_request_service as service


class MasterDataFingerprintTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(self.engine.dispose)

        MasterDataRequest.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.addCleanup(self.db.close)

        self.actor = SimpleNamespace(
            id=uuid4(),
            business_id=uuid4(),
        )

        self.operation = "supplier_create"
        self.key = uuid4()

        self.payload = SupplierCreate(
            name="Synthetic supplier",
            cnic="0012345678901",
        )

        self.secret = bytes.fromhex("11" * 32)

        self.secret_patch = self.enterContext(
            patch.object(
                service,
                "fingerprint_secret",
                return_value=self.secret,
            )
        )

    def fingerprint(self, payload=None):
        return service.request_fingerprint(
            payload or self.payload
        )

    def reserve(self, fingerprint):
        return service.reserve_request(
            self.db,
            self.actor,
            self.operation,
            self.key,
            fingerprint,
        )

    def complete(self):
        service.complete_request(
            self.db,
            self.actor,
            self.operation,
            self.key,
            {"id": "synthetic-result"},
        )
        self.db.commit()

    def test_hmac_matches_reference_implementation(self):
        canonical = json.dumps(
            self.payload.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")

        expected = hmac.new(
            self.secret,
            canonical,
            hashlib.sha256,
        ).hexdigest()

        fingerprint = self.fingerprint()

        self.assertEqual(fingerprint.current, expected)
        self.assertEqual(len(fingerprint.current), 64)
        self.assertNotEqual(
            fingerprint.current,
            fingerprint.legacy,
        )

    def test_identical_payload_is_deterministic(self):
        self.assertEqual(
            self.fingerprint(),
            self.fingerprint(),
        )

    def test_changed_secret_changes_hmac(self):
        first = self.fingerprint()

        self.secret_patch.return_value = bytes.fromhex(
            "22" * 32
        )

        second = self.fingerprint()

        self.assertNotEqual(first.current, second.current)
        self.assertEqual(first.legacy, second.legacy)

    def test_sensitive_field_change_changes_fingerprint(self):
        changed = self.payload.model_copy(
            update={"cnic": "0098765432101"}
        )

        self.assertNotEqual(
            self.fingerprint().current,
            self.fingerprint(changed).current,
        )

    def test_new_request_stores_only_hmac(self):
        fingerprint = self.fingerprint()

        self.assertIsNone(self.reserve(fingerprint))

        row = self.db.scalar(
            select(MasterDataRequest)
        )

        self.assertEqual(
            row.fingerprint, fingerprint.current
        )

        self.assertNotEqual(
            row.fingerprint, fingerprint.legacy
        )

    def test_hmac_request_replays(self):
        fingerprint = self.fingerprint()

        self.reserve(fingerprint)
        self.complete()

        self.assertEqual(
            self.reserve(self.fingerprint()),
            {"id": "synthetic-result"},
        )

    def test_changed_payload_rejected(self):
        self.reserve(self.fingerprint())
        self.complete()

        changed = self.payload.model_copy(
            update={"name": "Changed supplier"}
        )

        with self.assertRaises(HTTPException) as error:
            self.reserve(self.fingerprint(changed))

        self.assertEqual(
            error.exception.status_code, 409
        )

    def test_legacy_request_replays(self):
        fingerprint = self.fingerprint()

        self.db.add(MasterDataRequest(
            business_id=self.actor.business_id,
            actor_id=self.actor.id,
            operation=self.operation,
            request_key=self.key,
            fingerprint=fingerprint.legacy,
            result={"id": "legacy-result"},
        ))

        self.db.commit()

        self.assertEqual(
            self.reserve(fingerprint),
            {"id": "legacy-result"},
        )

    def test_legacy_changed_payload_rejected(self):
        fingerprint = self.fingerprint()

        self.db.add(MasterDataRequest(
            business_id=self.actor.business_id,
            actor_id=self.actor.id,
            operation=self.operation,
            request_key=self.key,
            fingerprint=fingerprint.legacy,
            result={"id": "legacy-result"},
        ))

        self.db.commit()

        changed = SupplierCreate(name="Different supplier")

        with self.assertRaises(HTTPException) as error:
            self.reserve(self.fingerprint(changed))

        self.assertEqual(
            error.exception.status_code, 409
        )

    def test_fingerprint_repr_hides_values(self):
        fingerprint = self.fingerprint()

        self.assertNotIn(
            fingerprint.current, repr(fingerprint)
        )

        self.assertNotIn(
            fingerprint.legacy, repr(fingerprint)
        )


class FingerprintConfigurationTests(unittest.TestCase):

    def test_missing_secret_fails_closed(self):
        with patch.dict(service.os.environ, {}, clear=True):
            with patch.object(
                service, "dotenv_values", return_value={}
            ):
                with self.assertRaises(RuntimeError):
                    service.fingerprint_secret()

    def test_invalid_secret_fails_closed(self):
        for value in ("", "short", "z" * 64):
            with self.subTest(value=value):
                with patch.dict(
                    service.os.environ,
                    {"MASTER_DATA_FINGERPRINT_SECRET": value},
                    clear=True,
                ):
                    with self.assertRaises(RuntimeError):
                        service.fingerprint_secret()

    def test_environment_secret_loaded(self):
        with patch.dict(
            service.os.environ,
            {"MASTER_DATA_FINGERPRINT_SECRET": "33" * 32},
            clear=True,
        ):
            self.assertEqual(
                service.fingerprint_secret(),
                bytes.fromhex("33" * 32),
            )

    def test_guarded_test_secret_is_independent(self):
        with patch.dict(
            service.os.environ,
            {
                "M0_TEST_MODE": "1",
                "MASTER_DATA_FINGERPRINT_SECRET": "44" * 32,
            },
            clear=True,
        ):
            with patch(
                "app.database.m0_test_guard.load_test_settings",
                return_value={
                    "MASTER_DATA_FINGERPRINT_SECRET": "55" * 32
                },
            ):
                self.assertEqual(
                    service.fingerprint_secret(),
                    bytes.fromhex("55" * 32),
                )


if __name__ == "__main__":
    unittest.main()
