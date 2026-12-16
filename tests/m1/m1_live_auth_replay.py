"""Interactive, guarded provider replay check using one synthetic test account.

Run locally in a private terminal. Never print credentials or tokens.
"""

import getpass
import os
from uuid import UUID

from fastapi import HTTPException

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection


ALLOWED_SYNTHETIC_USERS = {
    UUID("19d25072-43bb-45af-89d2-fc4f63065f0c"),
    UUID("9aacfaf2-b2aa-4cc5-a1bd-2e3a538673d5"),
}


def main() -> None:
    settings = load_test_settings()
    runtime_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    identity = verify_connection(runtime_url, "smb_pos_m0_runtime")
    key = getpass.getpass("SMB-POS-TEST publishable/anon key (hidden): ").strip()
    email = input("Synthetic Auth email: ").strip()
    password = getpass.getpass("Synthetic Auth password (hidden): ")
    if not key or not email or not password:
        raise RuntimeError("Test credentials are required")
    os.environ["DATABASE_URL"] = runtime_url
    os.environ["SUPABASE_URL"] = PROJECT_URL
    os.environ["SUPABASE_KEY"] = key

    from app.auth.dependencies import get_authenticated_actor
    from app.auth.actor import resolve_actor
    from app.auth.session_revocation import register_app_session, revoke_request_session
    from app.auth.supabase_auth import new_auth_client
    from app.database.connection import SessionLocal
    from app.database.tenant_context import bind_verified_actor

    first = new_auth_client().auth.sign_in_with_password({"email": email, "password": password})
    second = new_auth_client().auth.sign_in_with_password({"email": email, "password": password})
    if UUID(str(first.user.id)) not in ALLOWED_SYNTHETIC_USERS or first.user.id != second.user.id:
        raise RuntimeError("Auth identity is not an approved synthetic test user")
    if first.session.refresh_token == second.session.refresh_token:
        raise RuntimeError("Independent sessions were not established")
    for verified in (first, second):
        with SessionLocal() as db:
            bind_verified_actor(db, UUID(str(verified.user.id)))
            actor = resolve_actor(db, verified.user.id)
            register_app_session(db, verified.session.access_token, actor)
    first_actor = get_authenticated_actor(first.session.access_token)
    second_actor = get_authenticated_actor(second.session.access_token)
    if first_actor.id != second_actor.id or first_actor.is_platform_admin:
        raise RuntimeError("Unexpected synthetic actor mapping")
    revoke_request_session(first.session.access_token, first.session.refresh_token)
    try:
        get_authenticated_actor(first.session.access_token)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise RuntimeError("Retained access-token denial was unexpected") from None
    else:
        raise RuntimeError("Retained access token was accepted")
    try:
        new_auth_client().auth.refresh_session(first.session.refresh_token)
    except Exception:
        pass
    else:
        raise RuntimeError("Revoked refresh token was replayed successfully")
    if get_authenticated_actor(second.session.access_token).id != second_actor.id:
        raise RuntimeError("Independent session was disrupted")
    sibling_refresh = new_auth_client().auth.refresh_session(second.session.refresh_token)
    if sibling_refresh.user.id != second.user.id:
        raise RuntimeError("Independent refresh session was disrupted")
    if get_authenticated_actor(sibling_refresh.session.access_token).id != second_actor.id:
        raise RuntimeError("Independent refreshed access was denied")
    print(f"PASS: {identity['role']} on guarded {identity['database']}; retained access denied, revoked refresh replay denied, sibling access and refresh retained")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("FAIL: guarded synthetic provider replay check; no credentials or tokens were printed") from None
