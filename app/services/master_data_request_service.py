import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models.master_data_request import MasterDataRequest


ALLOWED_OPERATIONS = frozenset({
    "supplier_create",
    "supplier_category_create",
})


@dataclass(frozen=True, repr=False)
class RequestFingerprint:
    current: str
    legacy: str


def fingerprint_secret():
    key = "MASTER_DATA_FINGERPRINT_SECRET"

    if os.getenv("M0_TEST_MODE") == "1":
        from app.database.m0_test_guard import load_test_settings

        value = load_test_settings().get(key, "")
    else:
        value = os.getenv(key)

        if value is None:
            env_file = Path(__file__).resolve().parents[2] / ".env"
            value = dotenv_values(env_file).get(key, "")

    if not re.fullmatch(r"[0-9a-fA-F]{64}", value or ""):
        raise RuntimeError(
            "Master data fingerprint secret is missing or invalid"
        )

    return bytes.fromhex(value)


def request_fingerprint(payload):
    canonical = json.dumps(
        payload.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return RequestFingerprint(
        current=hmac.new(
            fingerprint_secret(),
            canonical,
            hashlib.sha256,
        ).hexdigest(),
        legacy=hashlib.sha256(canonical).hexdigest(),
    )


def request_identity(actor, operation, request_key):
    if operation not in ALLOWED_OPERATIONS:
        raise ValueError("Unsupported master data operation")

    return {
        "business_id": actor.business_id,
        "actor_id": actor.id,
        "operation": operation,
        "request_key": request_key,
    }


def identity_conditions(identity):
    return [
        getattr(MasterDataRequest, field) == value
        for field, value in identity.items()
    ]


def reserve_request(
    db, actor, operation, request_key, fingerprint
):
    identity = request_identity(
        actor, operation, request_key
    )

    if not isinstance(fingerprint, RequestFingerprint):
        raise TypeError("Invalid master data fingerprint")

    dialect = db.get_bind().dialect.name

    if dialect == "postgresql":
        insert = pg_insert
    elif dialect == "sqlite":
        insert = sqlite_insert
    else:
        raise RuntimeError(
            "Unsupported idempotency database dialect"
        )

    statement = (
        insert(MasterDataRequest)
        .values(**identity, fingerprint=fingerprint.current)
        .on_conflict_do_nothing(
            index_elements=[
                "business_id",
                "actor_id",
                "operation",
                "request_key",
            ]
        )
        .returning(MasterDataRequest.request_key)
    )

    inserted = db.execute(statement).scalar_one_or_none()

    if inserted is not None:
        return None

    existing = db.execute(
        select(MasterDataRequest)
        .where(*identity_conditions(identity))
    ).scalar_one_or_none()

    if existing is None:
        raise HTTPException(
            409, "Request state unavailable; retry safely"
        )

    current_match = hmac.compare_digest(
        existing.fingerprint, fingerprint.current
    )

    legacy_match = hmac.compare_digest(
        existing.fingerprint, fingerprint.legacy
    )

    if not (current_match or legacy_match):
        raise HTTPException(
            409,
            "Request key already used with different data",
        )

    if existing.result is None:
        raise HTTPException(
            409, "Request has not completed"
        )

    return existing.result


def complete_request(
    db, actor, operation, request_key, result
):
    if not isinstance(result, dict):
        raise ValueError("Request result must be a dictionary")

    identity = request_identity(
        actor, operation, request_key
    )

    statement = (
        update(MasterDataRequest)
        .where(
            *identity_conditions(identity),
            MasterDataRequest.result.is_(None),
        )
        .values(result=result)
        .returning(MasterDataRequest.request_key)
    )

    completed = db.execute(statement).scalar_one_or_none()

    if completed is None:
        raise RuntimeError(
            "Master data request completion failed"
        )
