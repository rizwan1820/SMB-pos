from fastapi import Depends, HTTPException
from sqlalchemy import select

from app.auth.dependencies import get_tenant_read
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.role import Role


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
