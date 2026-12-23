"""Tenant administration policy checked inside each mutation transaction."""

import json
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, text

from app.models.permission import Permission
from app.models.business import Business
from app.models.profile import Profile
from app.models.role import Role
from app.models.role_permission import RolePermission


ADMIN_PERMISSIONS = frozenset({
    "users.read", "users.invite", "roles.read", "roles.manage", "users.assign_role", "users.deactivate", "pos.checkout", "report.dashboard",
    "products.create", "products.update",
    "inventory.opening.post",
    "suppliers.read",
    "suppliers.create",
    "suppliers.update",
    "suppliers.archive",
    "suppliers.reactivate",
    "suppliers.category.manage",
})

OWNER_MANAGED_PERMISSIONS = frozenset({
    "pos.checkout", "report.dashboard",
    "products.create", "products.update",
    "inventory.opening.post",
    "suppliers.read",
    "suppliers.create",
    "suppliers.update",
    "suppliers.archive",
    "suppliers.reactivate",
    "suppliers.category.manage",
})


def lock_tenant_and_authorize(db, actor, permission: str) -> tuple[Profile, Role, set[str]]:
    # All administration mutations serialize on this tenant row. The M1.2
    # lock-only grant allows SELECT FOR UPDATE but rejects actual updates.
    if db.execute(select(Business.id).where(Business.id == actor.business_id)
                  .with_for_update()).first() is None:
        raise HTTPException(status_code=403, detail="Business unavailable")
    profile = db.execute(select(Profile).where(Profile.id == actor.id,
                                               Profile.business_id == actor.business_id,
                                               Profile.status == "active")).scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=403, detail="Account unavailable")
    role = db.execute(select(Role).where(Role.id == profile.role_id,
                                         Role.business_id == actor.business_id)).scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=403, detail="Role unavailable")
    grants = set(db.execute(select(Permission.name)
                            .join(RolePermission, RolePermission.permission_id == Permission.id)
                            .where(RolePermission.role_id == role.id,
                                   RolePermission.business_id == actor.business_id)).scalars())
    if permission not in grants:
        raise HTTPException(status_code=403, detail="Permission denied")
    return profile, role, grants


def role_grants(db, business_id, role_id) -> set[str]:
    return set(db.execute(select(Permission.name)
                          .join(RolePermission, RolePermission.permission_id == Permission.id)
                          .where(RolePermission.role_id == role_id,
                                 RolePermission.business_id == business_id)).scalars())


def audit_admin(db, actor, action: str, target_id, details: dict) -> None:
    db.execute(text("""INSERT INTO public.admin_audit_events
        (id,business_id,actor_id,action,target_id,details)
        VALUES (:id,:business_id,:actor_id,:action,:target_id,CAST(:details AS jsonb))"""),
        {"id": uuid4(), "business_id": actor.business_id, "actor_id": actor.id,
         "action": action, "target_id": target_id, "details": json.dumps(details, sort_keys=True)})
