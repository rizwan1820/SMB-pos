from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, or_, select, String, cast

from app.models.business import Business
from app.models.app_session import AppSession
from app.models.profile import Profile
from app.models.role import Role


@dataclass(frozen=True)
class Actor:
    id: UUID
    name: str
    business_id: UUID
    role_id: UUID
    status: str
    is_platform_admin: bool
    created_at: datetime
    email: str | None = None
    phone: str | None = None
    designation: str | None = None
    currency: str | None = None
    session_epoch: int | None = None
    timezone: str | None = None


def resolve_actor(db, user_id: str, session_id: UUID | None = None) -> Actor:
    # The actor-only bootstrap transaction can read only its own profile.
    # Bind the derived tenant before consulting business or role rows.
    # Only a visible active profile can supply the transaction's business ID.
    profile = db.execute(
        select(Profile, func.set_config("app.business_id", cast(Profile.business_id, String), True))
        .where(Profile.id == user_id, Profile.status == "active")
    ).scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=403, detail="Account unavailable")
    session_active = (select(AppSession.session_id)
                      .where(AppSession.session_id == session_id,
                             AppSession.profile_id == profile.id,
                             AppSession.business_id == profile.business_id,
                             AppSession.epoch == profile.session_epoch).exists()) if session_id else None
    statement = (
        select(Business.id, session_active, Business.currency, Business.timezone)
        if session_id
        else select(Business.id, Business.currency, Business.timezone)
    )
    business_and_role = db.execute(statement
        .join(Role, (Role.business_id == Business.id) & (Role.id == profile.role_id))
        .where(Business.id == profile.business_id,
               or_(Business.status == "active", profile.is_platform_admin))).first()
    if business_and_role is None:
        raise HTTPException(status_code=403, detail="Account unavailable")
    if session_id and not business_and_role[1]:
        raise HTTPException(status_code=401, detail="Session revoked")

    return Actor(
        id=profile.id,
        name=profile.name,
        business_id=profile.business_id,
        role_id=profile.role_id,
        status=profile.status,
        is_platform_admin=profile.is_platform_admin,
        created_at=profile.created_at,
        email=profile.email,
        phone=profile.phone,
        designation=profile.designation,
        currency=business_and_role[-2],
        timezone=business_and_role[-1],
        session_epoch=profile.session_epoch,
    )
