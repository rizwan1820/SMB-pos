from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import get_current_user
from app.models.profile import Profile
from app.schemas.role import RoleCreate
from app.services import role_service

router = APIRouter()


@router.post("/roles")
def create_role(
    role: RoleCreate,
    current_user: Profile = Depends(get_current_user),
):
    raise HTTPException(status_code=403, detail="Role creation pending approved role-management policy")


@router.get("/my-roles")
def get_my_roles(current_user: Profile = Depends(get_current_user)):
    return role_service.get_roles_for_business(current_user)
