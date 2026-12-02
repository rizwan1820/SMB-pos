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
    profile = db.execute(
        select(Profile)
        .join(Business, Business.id == Profile.business_id)
        .join(Role, (Role.id == Profile.role_id) & (Role.business_id == Profile.business_id))
        .where(
            Profile.id == user_id,
            Profile.status == "active",
            or_(Business.status == "active", Profile.is_platform_admin.is_(True)),
        )
    ).scalar_one_or_none()
    if profile is None:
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
