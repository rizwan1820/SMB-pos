from contextlib import closing
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.supabase_auth import new_auth_client
from app.database.connection import SessionLocal
from app.auth.actor import resolve_actor
from app.auth.platform_audit import record_platform_access
from app.auth.session_revocation import is_revoked, require_active_app_session
from app.database.tenant_context import bind_verified_actor


security = HTTPBearer(auto_error=False)


def get_session_token(
    access_token: str | None = Cookie(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> str:
    token = credentials.credentials if credentials else access_token
    if not token:
        raise HTTPException(status_code=401, detail="Missing authentication token")
    return token


def get_optional_session_token(
    access_token: str | None = Cookie(default=None),
) -> str | None:
    # Logout selects only this browser's cookie session; ignore bearer headers.
    return access_token


def get_authenticated_actor(token: str = Depends(get_session_token)):
    if is_revoked(token):
        raise HTTPException(status_code=401, detail="Session revoked")

    try:
        with closing(new_auth_client().auth) as auth:
            response = auth.get_user(token)

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication"
        )

    if not response.user:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication"
        )

    user_id = response.user.id

    db = SessionLocal()

    try:
        bind_verified_actor(db, UUID(str(user_id)))
        actor = resolve_actor(db, user_id)
        require_active_app_session(db, token, actor)
        return actor

    finally:
        db.close()


def get_current_user(current_user=Depends(get_authenticated_actor)):
    """Tenant operations never inherit platform-administrator scope."""
    if current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="Tenant operation unavailable")
    return current_user


def require_platform_admin(request: Request, current_user=Depends(get_authenticated_actor)):
    if not current_user.is_platform_admin:
        raise HTTPException(
            status_code=403,
            detail="Platform admin access required"
        )

    record_platform_access(current_user.id, request)
    return current_user
