
import os

from app.auth.dependencies import authenticated_read, get_session_token, get_authenticated_actor, get_current_user, get_optional_session_token, get_tenant_read
from app.auth.session_revocation import revoke_request_session
from app.auth.permissions import DashboardPermissionDenied, require_permission
from app.auth.admin_policy import ADMIN_PERMISSIONS, role_grants
from app.schemas.user import UserCreate
from app.schemas.user import UserLogin
from app.schemas.user import UserRoleUpdate
from app.schemas.user import EmployeeInvite, EmployeeInviteActivation, EmployeeInviteCompletion
from app.services import invitation_service, report_service, user_service
from app.schemas.report import ReportRange
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from uuid import UUID
from typing import Literal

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
def get_users(
    verified=Depends(require_permission("users.read")),
    include_permissions: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    include_total: bool = False,
    search: str = "",
    sort_by: Literal[
        "name", "email", "designation",
        "role", "status", "created_at"
    ] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
):
    current_user, db = verified

    users = user_service.get_users_in_transaction(
        db, current_user, limit, offset,
        include_total=include_total,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    if include_permissions:
        grants = role_grants(
            db, current_user.business_id, current_user.role_id
        ) & ADMIN_PERMISSIONS

        if include_total:
            return {**users, "permissions": sorted(grants)}

        return {"users": users, "permissions": sorted(grants)}

    return users


@router.get("/users/seats")
def get_employee_seats(verified=Depends(require_permission("users.read"))):
    current_user, db = verified
    return invitation_service.seat_summary_in_transaction(db, current_user)


@router.post("/users/invitations", status_code=202)
def invite_employee(payload: EmployeeInvite, current_user=Depends(get_current_user)):
    return invitation_service.invite_employee(payload, current_user)


@router.post("/users/invitations/{invitation_id}/reconcile")
def reconcile_employee_invitation(invitation_id: UUID,
                                  current_user=Depends(get_current_user)):
    return invitation_service.reconcile_invitation(invitation_id, current_user)


@router.post("/users/invitations/activate")
def activate_employee_invitation(payload: EmployeeInviteActivation):
    # The provider-verified invitee has no active local profile yet.
    return invitation_service.activate_invitation(payload)


@router.post("/users/invitations/complete")
def complete_employee_invitation(payload: EmployeeInviteCompletion):
    # Prove an uncertain password update by provider login; never repeat it.
    return invitation_service.complete_activation(payload)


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

@router.get("/workspace/bootstrap")
def bootstrap_dashboard(response: Response, token: str = Depends(get_session_token), include_permissions: bool = False):
    response.headers["Cache-Control"] = "private, no-store"
    with authenticated_read(token) as (actor, db):
        dashboard = None
        if not actor.is_platform_admin:
            get_current_user(actor)
            try:
                dashboard = report_service.dashboard_in_transaction(db, ReportRange.today, None, None, actor)
            except DashboardPermissionDenied:
                pass  # Dashboard denial must not deny the verified workspace.
        result = {"actor": user_service.current_user_response(actor), "dashboard": dashboard,
                  "dashboard_allowed": dashboard is not None}
        if include_permissions:
            result["permissions"] = [] if actor.is_platform_admin else sorted(
                role_grants(db, actor.business_id, actor.role_id) & ADMIN_PERMISSIONS
            )
        return result


@router.get("/me")
def get_me(token: str = Depends(get_session_token), include_permissions: bool = False):
    with authenticated_read(token) as (actor, db):
        result = user_service.current_user_response(actor)
        if include_permissions:
            result["permissions"] = [] if actor.is_platform_admin else sorted(
                role_grants(db, actor.business_id, actor.role_id) & ADMIN_PERMISSIONS
            )
        return result


@router.get("/me/permissions")
def get_my_permissions(verified=Depends(get_tenant_read, scope="function")):
    current_user, db = verified
    return {"permissions": sorted(role_grants(db, current_user.business_id,
                                              current_user.role_id) & ADMIN_PERMISSIONS)}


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
