
import os

from app.auth.dependencies import get_authenticated_actor, get_current_user, get_optional_session_token
from app.auth.session_revocation import revoke_request_session
from app.auth.permissions import require_permission
from app.auth.admin_policy import ADMIN_PERMISSIONS, role_grants
from app.database.tenant_context import tenant_session
from app.schemas.user import UserCreate
from app.schemas.user import UserLogin
from app.schemas.user import UserRoleUpdate
from app.services import user_service
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from uuid import UUID

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
IS_PRODUCTION = ENVIRONMENT == "production"

router = APIRouter()


@router.post("/users")
def create_user(
    user: UserCreate,
    current_user=Depends(get_current_user),
):
    # No approved membership-creation policy exists yet. Fail closed.
    raise HTTPException(status_code=403, detail="User creation pending approved membership policy")


@router.get("/users")
def get_users(current_user=Depends(require_permission("users.read")),
              limit: int = Query(default=50, ge=1, le=100),
              offset: int = Query(default=0, ge=0)):
    return user_service.get_users(current_user, limit, offset)


@router.patch("/users/{user_id}/role")
def assign_user_role(user_id: UUID, payload: UserRoleUpdate,
                     current_user=Depends(get_current_user)):
    return user_service.assign_role(user_id, payload.role_id, current_user)


@router.post("/users/{user_id}/deactivate")
def deactivate_user(user_id: UUID, current_user=Depends(get_current_user)):
    return user_service.deactivate_user(user_id, current_user)

@router.post("/login")
def login(user: UserLogin, response: Response):
    session = user_service.login_user(user)

    response.set_cookie(
        key="access_token",
        value=session.access_token,
        httponly=True,
        secure=IS_PRODUCTION,
        samesite="none" if IS_PRODUCTION else "lax",
        max_age=session.expires_in,
    )

    response.set_cookie(
        key="refresh_token",
        value=session.refresh_token,
        httponly=True,
        secure=IS_PRODUCTION,
        samesite="none" if IS_PRODUCTION else "lax",
        max_age=60 * 60 * 24 * 30,
    )

    return {
        "message": "Login successful"
    }

@router.get("/me")
def get_me(current_user = Depends(get_authenticated_actor)):
    return user_service.current_user_response(current_user)


@router.get("/me/permissions")
def get_my_permissions(current_user=Depends(get_current_user)):
    db = tenant_session(current_user)
    try:
        return {"permissions": sorted(role_grants(db, current_user.business_id,
                                                   current_user.role_id) & ADMIN_PERMISSIONS)}
    finally:
        db.close()

@router.post("/logout")
def logout(
    response: Response,
    token: str | None = Depends(get_optional_session_token),
    refresh_token: str | None = Cookie(default=None),
):
    revoke_request_session(token, refresh_token)
    response.delete_cookie(
        key="access_token",
        secure=IS_PRODUCTION,
        httponly=True,
        samesite="none" if IS_PRODUCTION else "lax",
    )

    response.delete_cookie(
        key="refresh_token",
        secure=IS_PRODUCTION,
        httponly=True,
        samesite="none" if IS_PRODUCTION else "lax",
    )

    return {"message": "Logged out successfully"}
