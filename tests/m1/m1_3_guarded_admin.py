"""Rollback-contained M1.3 service checks under the guarded non-owner runtime."""

import base64
import json
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.auth.actor import Actor, resolve_actor
from app.auth.session_revocation import register_app_session, require_active_app_session
from app.database.m0_test_guard import load_test_settings, verify_connection
from app.database.tenant_context import tenant_session
from app.models.profile import Profile
from app.models.role import Role
from app.schemas.role import RoleCreate, RoleUpdate
from app.services import role_service, user_service
from tests.m1.link_test_profiles import ACCOUNTS


def token(session_id) -> str:
    claims = base64.urlsafe_b64encode(json.dumps({"session_id": str(session_id)}).encode()).decode().rstrip("=")
    return f"header.{claims}.synthetic"


def main() -> None:
    settings = load_test_settings()
    verify_connection(settings["M0_TEST_DATABASE_URL"], "smb_pos_m0_migrator")
    raw = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    migrator = create_engine(make_url(settings["M0_TEST_DATABASE_URL"]).set(drivername="postgresql+psycopg"),
                             connect_args={"sslmode": "require", "connect_timeout": 8})
    created_ids = []
    session_ids = []
    try:
        with migrator.connect() as check:
            check.execute(text("SET TRANSACTION READ ONLY"))
            if check.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "d94e5f607182":
                raise RuntimeError("M1.3 guarded revision mismatch")
            check.rollback()
        with engine.connect() as conn:
            outer = conn.begin()
            factory = sessionmaker(bind=conn, join_transaction_mode="create_savepoint", autoflush=False)
            open_session = lambda actor: tenant_session(actor, factory)
            with patch.object(role_service, "tenant_session", open_session), \
                 patch.object(user_service, "tenant_session", open_session):
                try:
                    for actor_id, _, business_id, _ in ACCOUNTS:
                        with open_session(Actor(actor_id, "Synthetic", business_id, uuid4(), "active", False,
                                                datetime.now(timezone.utc))) as db:
                            profile = db.execute(select(Profile).where(Profile.id == actor_id)).scalar_one()
                            role = db.execute(select(Role).where(Role.id == profile.role_id)).scalar_one()
                            if not role.is_owner or role.business_id != business_id:
                                raise RuntimeError("Approved Owner role not active")
                            role_id = role.id
                            db.rollback()
                        actor = Actor(actor_id, "Synthetic", business_id, role_id, "active", False,
                                      datetime.now(timezone.utc))
                        roles = role_service.get_role_details(actor)
                        if not any(row["id"] == role_id and row["is_owner"] for row in roles):
                            raise RuntimeError("Owner role list missing")
                        created = role_service.create_role(RoleCreate(name=f"Rollback admin {str(business_id)[:8]}",
                            permission_names=["users.read", "roles.read"]), actor)
                        created_ids.append(created["id"])
                        role_service.update_role(created["id"], RoleUpdate(name="Rollback admin updated",
                            permission_names=["users.read"], expected_name=f"Rollback admin {str(business_id)[:8]}",
                            expected_permission_names=["users.read", "roles.read"]), actor)
                        session_id = uuid4()
                        session_ids.append(session_id)
                        jwt = token(session_id)
                        with open_session(actor) as db:
                            register_app_session(db, jwt, actor)
                            require_active_app_session(db, jwt, actor)
                            if resolve_actor(db, actor_id, session_id=session_id).id != actor_id:
                                raise RuntimeError("Verified session actor mismatch")
                            try:
                                resolve_actor(db, actor_id, session_id=uuid4())
                            except HTTPException as exc:
                                if exc.status_code != 401:
                                    raise
                            else:
                                raise RuntimeError("Unregistered session accepted")
                            db.rollback()
                        try:
                            user_service.deactivate_user(actor_id, actor)
                        except HTTPException as exc:
                            if exc.status_code != 403:
                                raise
                        except Exception as exc:
                            if getattr(getattr(exc, "orig", None), "sqlstate", None) != "P0001":
                                raise
                        else:
                            raise RuntimeError("Last Owner deactivation succeeded")
                finally:
                    outer.rollback()
        with migrator.connect() as check:
            check.execute(text("SET TRANSACTION READ ONLY"))
            if check.execute(text("SELECT count(*) FROM public.app_sessions WHERE session_id=ANY(:ids)"),
                             {"ids": session_ids}).scalar_one() != 0:
                raise RuntimeError("Rollback leaked an app session")
            if check.execute(text("SELECT count(*) FROM public.roles WHERE id=ANY(:ids)"),
                             {"ids": created_ids}).scalar_one() != 0:
                raise RuntimeError("Rollback leaked a role")
            check.rollback()
        print("PASS: guarded non-owner two-tenant Owner roles, role service writes, app sessions and last-owner denial; outer rollback")
    finally:
        engine.dispose()
        migrator.dispose()


if __name__ == "__main__":
    main()
