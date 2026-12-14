from fastapi import Depends, HTTPException
from sqlalchemy import select

from app.auth.dependencies import get_tenant_read
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.role import Role


def has_permission(db, actor, permission_name: str) -> bool:
    """Read current grants in the caller's verified tenant transaction."""
    if actor.is_platform_admin:
        return False
    return db.execute(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .where(RolePermission.role_id == actor.role_id,
               Role.business_id == actor.business_id,
               RolePermission.business_id == actor.business_id,
               Permission.name == permission_name)
    ).scalar_one_or_none() is not None


class DashboardPermissionDenied(HTTPException):
    def __init__(self):
        super().__init__(status_code=403, detail="Dashboard permission required",
                         headers={"Cache-Control": "private, no-store"})


def require_permission(permission_name: str):

    def permission_checker(verified=Depends(get_tenant_read, scope="function")):
        current_user, db = verified
        statement = (
            select(Permission)
            .join(
                RolePermission,
                RolePermission.permission_id == Permission.id
            )
            .join(Role, Role.id == RolePermission.role_id)
            .where(
                RolePermission.role_id == current_user.role_id,
                Role.business_id == current_user.business_id,
                RolePermission.business_id == current_user.business_id,
                Permission.name == permission_name
            )
        )

        permission = db.execute(statement).scalar_one_or_none()

        if permission is None:
            raise HTTPException(
                status_code=403,
                detail="Permission denied"
            )

        return verified


    return permission_checker
