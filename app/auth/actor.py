from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select

from app.models.business import Business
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


def resolve_actor(db, user_id: str) -> Actor:
    # The actor-only bootstrap transaction can read only its own profile.
    # Bind the derived tenant before consulting business or role rows.
    from app.database.tenant_context import bind_derived_business

    profile = db.execute(
        select(Profile).where(Profile.id == user_id, Profile.status == "active")
    ).scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=403, detail="Account unavailable")
    bind_derived_business(db, profile.business_id)
    business_and_role = db.execute(
        select(Business.id)
        .join(Role, (Role.business_id == Business.id) & (Role.id == profile.role_id))
        .where(Business.id == profile.business_id,
               or_(Business.status == "active", profile.is_platform_admin))
    ).first()
    if business_and_role is None:
        raise HTTPException(status_code=403, detail="Account unavailable")

    return Actor(
        id=profile.id,
        name=profile.name,
        business_id=profile.business_id,
        role_id=profile.role_id,
        status=profile.status,
        is_platform_admin=profile.is_platform_admin,
        created_at=profile.created_at,
    )
