from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.auth.admin_policy import ADMIN_PERMISSIONS, OWNER_MANAGED_PERMISSIONS, audit_admin, lock_tenant_and_authorize, role_grants
from app.database.tenant_context import tenant_session
from app.models.permission import Permission
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.profile import Profile


def _validated_grants(requested: list[str], actor_grants: set[str]) -> set[str]:
    names = set(requested)
    if len(names) != len(requested) or not names <= ADMIN_PERMISSIONS or not names <= actor_grants:
        raise HTTPException(status_code=403, detail="Permission grant exceeds authority")
    return names


def _set_grants(db, business_id, role_id, names: set[str]) -> None:
    permissions = dict(db.execute(select(Permission.name, Permission.id)
                                  .where(Permission.name.in_(names))).all())
    if set(permissions) != names:
        raise HTTPException(status_code=400, detail="Unknown permission")
    existing = {row.permission_id: row for row in db.execute(select(RolePermission)
                 .join(Permission, Permission.id == RolePermission.permission_id)
                 .where(RolePermission.business_id == business_id,
                        RolePermission.role_id == role_id,
                        Permission.name.in_(ADMIN_PERMISSIONS))).scalars()}
    wanted = set(permissions.values())
    for permission_id, row in existing.items():
        if permission_id not in wanted:
            db.delete(row)
    for permission_id in wanted - set(existing):
        db.add(RolePermission(business_id=business_id, role_id=role_id,
                              permission_id=permission_id))


def create_role(payload, actor):
    db = tenant_session(actor)
    try:
        _, actor_role, actor_grants = lock_tenant_and_authorize(db, actor, "roles.manage")
        requested = _validated_grants(payload.permission_names, actor_grants)
        if not actor_role.is_owner and requested & OWNER_MANAGED_PERMISSIONS:
            raise HTTPException(status_code=403, detail="Only Owners may grant protected permissions")
        name = payload.name.strip()
        if not name or name.casefold() == "owner":
            raise HTTPException(status_code=400, detail="Invalid role name")
        role = Role(id=uuid4(), business_id=actor.business_id, name=name)
        db.add(role)
        db.flush()
        _set_grants(db, actor.business_id, role.id, requested)
        audit_admin(db, actor, "role.created", role.id,
                    {"name": name, "permissions": sorted(requested)})
        db.commit()
        return {"id": role.id, "name": name, "is_owner": False,
                "permission_names": sorted(requested)}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Role already exists") from None
    finally:
        db.close()


def update_role(role_id, payload, actor):
    db = tenant_session(actor)
    try:
        profile, actor_role, actor_grants = lock_tenant_and_authorize(db, actor, "roles.manage")
        role = db.execute(select(Role).where(Role.id == role_id,
                                             Role.business_id == actor.business_id)
                          .with_for_update()).scalar_one_or_none()
        if role is None:
            raise HTTPException(status_code=404, detail="Role not found")
        if role.is_owner or (not actor_role.is_owner and role.id == profile.role_id):
            raise HTTPException(status_code=403, detail="Protected role")
        existing = role_grants(db, actor.business_id, role.id)
        existing_admin = existing & ADMIN_PERMISSIONS
        if (role.name != payload.expected_name or
                existing_admin != set(payload.expected_permission_names) or
                len(payload.expected_permission_names) != len(existing_admin)):
            raise HTTPException(status_code=409, detail="Role changed; reload before saving")
        if not actor_role.is_owner and not existing <= actor_grants:
            raise HTTPException(status_code=403, detail="Protected role")
        requested = _validated_grants(payload.permission_names, actor_grants)
        if not actor_role.is_owner and (requested ^ existing) & OWNER_MANAGED_PERMISSIONS:
            raise HTTPException(status_code=403, detail="Only Owners may change protected permissions")
        name = payload.name.strip()
        if not name or name.casefold() == "owner":
            raise HTTPException(status_code=400, detail="Invalid role name")
        old_name = role.name
        role.name = name
        _set_grants(db, actor.business_id, role.id, requested)
        if existing_admin != requested:
            db.execute(update(Profile).where(Profile.business_id == actor.business_id,
                                             Profile.role_id == role.id)
                       .values(session_epoch=Profile.session_epoch + 1))
        audit_admin(db, actor, "role.updated", role.id,
                    {"old_name": old_name, "old_permissions": sorted(existing_admin),
                     "name": name, "permissions": sorted(requested)})
        db.commit()
        return {"id": role.id, "name": name, "is_owner": False,
                "permission_names": sorted(requested)}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Role already exists") from None
    finally:
        db.close()


def get_roles_for_business(current_user):
    with tenant_session(current_user) as db:
        return get_roles_for_business_in_transaction(db, current_user)


def get_roles_for_business_in_transaction(db, current_user):
    business_id = current_user.business_id
    return (
        db.query(Role)
        .filter(Role.business_id == business_id)
        .all()
    )


def get_role_details(actor):
    with tenant_session(actor) as db:
        return get_role_details_in_transaction(db, actor)


def get_role_details_in_transaction(db, actor):
    roles = db.execute(select(Role).where(Role.business_id == actor.business_id)
                       .order_by(Role.name)).scalars().all()
    grants = {}
    for role_id, name in db.execute(
        select(RolePermission.role_id, Permission.name)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(RolePermission.business_id == actor.business_id, Permission.name.in_(ADMIN_PERMISSIONS))
    ):
        grants.setdefault(role_id, set()).add(name)
    return [{"id": role.id, "name": role.name, "is_owner": role.is_owner,
             "permission_names": sorted(grants.get(role.id, ()))}
            for role in roles]


def get_admin_permissions(actor):
    with tenant_session(actor) as db:
        return get_admin_permissions_in_transaction(db, actor)


def get_admin_permissions_in_transaction(db, actor):
    own = role_grants(db, actor.business_id, actor.role_id)
    can_grant = own & ADMIN_PERMISSIONS
    if not db.query(Role.is_owner).filter(Role.business_id == actor.business_id, Role.id == actor.role_id).scalar():
        can_grant.difference_update(OWNER_MANAGED_PERMISSIONS)
    return {"available": sorted(ADMIN_PERMISSIONS), "grantable": sorted(can_grant)}
