"""Transaction-local posting primitives. The calling use case owns commit and retry."""
import hashlib
import json
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.database.tenant_context import tenant_session
from app.models.business import Business
from app.models.permission import Permission
from app.models.posting import InvoiceCounter, PostingRequest
from app.models.profile import Profile
from app.models.role_permission import RolePermission


def checkout_fingerprint(payload):
    quantities = {}
    for line in payload.items:
        key = str(line.product_id)
        quantities[key] = quantities.get(key, Decimal(0)) + line.quantity
    def canonical(value):
        raw = format(value, "f")
        return raw.rstrip("0").rstrip(".") if "." in raw else raw
    data = payload.model_dump(mode="json", exclude={"items", "discount_amount"})
    data["items"] = {key: canonical(value) for key, value in quantities.items()}
    data["discount_amount"] = canonical(payload.discount_amount) if payload.discount_amount else "0"
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def claim_operation(db, actor, operation, key, fingerprint):
    identity = dict(business_id=actor.business_id, operation=operation, request_key=key)
    inserted = db.execute(insert(PostingRequest).values(**identity, actor_id=actor.id,
                          fingerprint=fingerprint).on_conflict_do_nothing(
                              index_elements=list(identity)).returning(PostingRequest)).scalar_one_or_none()
    if inserted is not None:
        return inserted, True
    row = db.execute(select(PostingRequest).filter_by(**identity, actor_id=actor.id)).scalar_one_or_none()
    if row is None:
        raise HTTPException(403, "Operation unavailable")
    return row, False


def begin_checkout(db, actor, key, payload):
    fingerprint = checkout_fingerprint(payload)
    row, owned = claim_operation(db, actor, "checkout", key, fingerprint)
    prefix = authorize_checkout(db, actor)
    if not owned:
        if row.fingerprint != fingerprint or row.result is None:
            raise HTTPException(409, "Operation key already used")
    return row, row.result, prefix


def authorize_checkout(db, actor):
    # Compatible across cashiers; serializes against the exclusive admin-change guard.
    business = db.execute(select(Business).where(Business.id == actor.business_id,
                          Business.status == "active").with_for_update(read=True)).scalar_one_or_none()
    allowed = db.execute(select(Profile.id).join(RolePermission, RolePermission.role_id == Profile.role_id)
                         .join(Permission, Permission.id == RolePermission.permission_id)
                         .where(Profile.id == actor.id, Profile.business_id == actor.business_id,
                                Profile.status == "active", Profile.role_id == actor.role_id,
                                RolePermission.business_id == actor.business_id,
                                Permission.name == "pos.checkout")).first()
    if business is None or allowed is None:
        raise HTTPException(403, "Checkout permission required")
    return (business.invoice_prefix or "INV").strip().upper().rstrip("-") or "INV"


def next_invoice_number(db, business_id, prefix):
    statement = insert(InvoiceCounter).values(business_id=business_id, document_type="sale_invoice",
                                              period="continuous", last_value=1)
    number = db.execute(statement.on_conflict_do_update(
        index_elements=["business_id", "document_type", "period"],
        set_={"last_value": InvoiceCounter.last_value + 1}).returning(InvoiceCounter.last_value)).scalar_one()
    return f"{prefix}-{number:06d}"


def checkout_status(actor, key):
    with tenant_session(actor) as db:
        authorize_checkout(db, actor)
        result = db.execute(select(PostingRequest.result).filter_by(business_id=actor.business_id,
                            operation="checkout", request_key=key, actor_id=actor.id)).scalar_one_or_none()
        if result is None:
            raise HTTPException(404, "Operation unavailable")
        return result


def opening_fingerprint(payload):
    """Canonical validated input, including the supplied date (never today's date)."""
    from datetime import date
    from uuid import UUID

    def canonical(value):
        if isinstance(value, Decimal):
            # Decimal.normalize() rounds under the ambient decimal context.
            # Fingerprints must preserve every validated source digit.
            raw = format(value, "f")
            return (raw.rstrip("0").rstrip(".") if "." in raw else raw) if value else "0"
        if isinstance(value, (date, UUID)):
            return str(value)
        if isinstance(value, dict):
            return {key: canonical(item) for key, item in value.items()}
        return value

    return hashlib.sha256(json.dumps(canonical(payload.model_dump()), sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()
