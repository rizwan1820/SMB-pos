from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import get_current_user
from app.auth.permissions import require_permission
from app.models.profile import Profile
from app.schemas.role import RoleCreate, RoleUpdate
from uuid import UUID
from app.services import role_service

router = APIRouter()


@router.post("/roles")
def create_role(
    role: RoleCreate,
    current_user: Profile = Depends(get_current_user),
):
    return role_service.create_role(role, current_user)


@router.get("/my-roles")
def get_my_roles(current_user: Profile = Depends(require_permission("roles.read"))):
    return role_service.get_roles_for_business(current_user)


@router.get("/roles")
def get_roles(current_user=Depends(require_permission("roles.read"))):
    return role_service.get_role_details(current_user)


@router.get("/roles/permissions")
def get_role_permissions(current_user=Depends(require_permission("roles.read"))):
    return role_service.get_admin_permissions(current_user)


@router.put("/roles/{role_id}")
def update_role(role_id: UUID, role: RoleUpdate,
                current_user=Depends(get_current_user)):
    return role_service.update_role(role_id, role, current_user)
