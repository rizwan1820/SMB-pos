from contextlib import closing
import logging
from app.auth.failure_policy import classify_auth_failure
from uuid import UUID

from app.auth.supabase_auth import new_auth_client, supabase
from app.auth.actor import Actor, resolve_actor
from app.auth.admin_policy import audit_admin, lock_tenant_and_authorize, role_grants
from app.auth.session_revocation import register_app_session
from app.database.connection import SessionLocal
from app.database.tenant_context import bind_verified_actor, tenant_session
from app.models.business import Business
from app.models.profile import Profile
from app.models.role import Role
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, or_
from app.services.pagination import paginate_query

def user_response(profile: Profile | Actor, role_name=None):
    return {
        "id": profile.id,
        "name": profile.name,
        "email": profile.email,
        "phone": profile.phone,
        "designation": profile.designation,
        "business_id": profile.business_id,
        "role_id": profile.role_id,
        "role": role_name,
        "status": profile.status,
        "is_platform_admin": profile.is_platform_admin,
        "created_at": profile.created_at,
    }


def current_user_response(actor: Actor):
    return {
        **user_response(actor),
        "currency": actor.currency,
        "timezone": actor.timezone,
    }


def create_user(user, current_user):
    raise HTTPException(status_code=403, detail="User creation pending approved membership policy")
    db = SessionLocal()

    try:
        business_id = (
            user.business_id
            if current_user.is_platform_admin
            else current_user.business_id
        )

        if business_id is None:
            raise HTTPException(
                status_code=400,
                detail="business_id is required for platform admin user creation"
            )

        business = db.get(Business, business_id)

        if not business:
            raise HTTPException(
                status_code=404,
                detail="Business not found"
            )

        role = (
            db.query(Role)
            .filter(
                Role.id == user.role_id,
                Role.business_id == business_id,
            )
            .first()
        )

        if not role:
            raise HTTPException(
                status_code=404,
                detail="Role not found"
            )

        try:
            auth_response = supabase.auth.admin.create_user({
                "email": user.email,
                "password": user.password,
                "email_confirm": True
            })
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Could not create authentication user"
            )

        auth_user = auth_response.user

        profile = Profile(
            id=auth_user.id,
            name=user.name,
            business_id=business_id,
            role_id=user.role_id
        )

        db.add(profile)
        db.commit()
        db.refresh(profile)

        return user_response(profile, role.name)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid business or role data"
        )

    finally:
        db.close()


def get_users(current_user, limit: int = 50, offset: int = 0):
    with tenant_session(current_user) as db:
        return get_users_in_transaction(db, current_user, limit, offset)


def get_users_in_transaction(
    db, current_user, limit, offset, *,
    include_total=False, search="",
    sort_by="created_at", sort_order="desc",
):
    query = (
        db.query(Profile, Role.name.label("role_name"))
        .join(Role, Role.id == Profile.role_id)
        .filter(
            Profile.business_id == current_user.business_id,
            Profile.is_platform_admin.is_(False),
            Role.business_id == current_user.business_id,
        )
    )

    search = search.strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(
            Profile.name.ilike(pattern),
            Profile.email.ilike(pattern),
            Profile.designation.ilike(pattern),
            Role.name.ilike(pattern),
            Profile.status.ilike(pattern),
        ))

    columns = {
        "name": Profile.name,
        "email": Profile.email,
        "designation": Profile.designation,
        "role": Role.name,
        "status": Profile.status,
        "created_at": Profile.created_at,
    }

    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid user sorting")

    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()
    query = query.order_by(ordering.nullslast(), Profile.id)

    result = paginate_query(
        query, limit=limit, offset=offset,
        include_total=include_total,
    )

    if include_total:
        result["items"] = [
            user_response(profile, role_name)
            for profile, role_name in result["items"]
        ]
        return result

    return [
        user_response(profile, role_name)
        for profile, role_name in result
    ]


def assign_role(target_id, role_id, actor):
    db = tenant_session(actor)
    try:
        _, actor_role, actor_grants = lock_tenant_and_authorize(db, actor, "users.assign_role")
        target = db.execute(select(Profile).where(Profile.id == target_id,
                                                  Profile.business_id == actor.business_id)
                            .with_for_update()).scalar_one_or_none()
        role = db.execute(select(Role).where(Role.id == role_id,
                                             Role.business_id == actor.business_id)).scalar_one_or_none()
        if target is None or role is None:
            raise HTTPException(status_code=404, detail="User or role not found")
        if target.is_platform_admin:
            raise HTTPException(status_code=403, detail="Platform identity is protected")
        if target.status != "active":
            raise HTTPException(status_code=403, detail="Inactive employee cannot be changed")
        old_role = db.execute(select(Role).where(Role.id == target.role_id,
                                                 Role.business_id == actor.business_id)).scalar_one()
        if not actor_role.is_owner:
            if target.id == actor.id or old_role.is_owner or role.is_owner:
                raise HTTPException(status_code=403, detail="Protected user or role")
            if not role_grants(db, actor.business_id, old_role.id) <= actor_grants:
                raise HTTPException(status_code=403, detail="Protected user or role")
            if not role_grants(db, actor.business_id, role.id) <= actor_grants:
                raise HTTPException(status_code=403, detail="Role exceeds authority")
        if target.role_id == role.id:
            return user_response(target, role.name)
        target.role_id = role.id
        db.flush()  # DB trigger increments session epoch and guards last owner.
        audit_admin(db, actor, "user.role_changed", target.id,
                    {"old_role_id": str(old_role.id), "role_id": str(role.id)})
        db.commit()
        return user_response(target, role.name)
    finally:
        db.close()


def deactivate_user(target_id, actor):
    db = tenant_session(actor)
    try:
        _, actor_role, actor_grants = lock_tenant_and_authorize(db, actor, "users.deactivate")
        target = db.execute(select(Profile).where(Profile.id == target_id,
                                                  Profile.business_id == actor.business_id)
                            .with_for_update()).scalar_one_or_none()
        if target is None:
            raise HTTPException(status_code=404, detail="User not found")
        if target.is_platform_admin:
            raise HTTPException(status_code=403, detail="Platform identity is protected")
        role = db.execute(select(Role).where(Role.id == target.role_id,
                                             Role.business_id == actor.business_id)).scalar_one()
        if not actor_role.is_owner and (role.is_owner or target.id == actor.id or
                                       not role_grants(db, actor.business_id, role.id) <= actor_grants):
            raise HTTPException(status_code=403, detail="Protected user")
        if target.status != "active":
            return user_response(target, role.name)
        target.status = "inactive"
        db.flush()  # Serializing tenant lock and trigger protect the final owner.
        audit_admin(db, actor, "user.deactivated", target.id,
                    {"old_status": "active", "status": "inactive"})
        db.commit()
        return user_response(target, role.name)
    finally:
        db.close()


logger = logging.getLogger(__name__)


def login_user(user):
    stage = "auth_provider"
    try:
        with closing(new_auth_client().auth) as auth:
            response = auth.sign_in_with_password({
                "email": user.email,
                "password": user.password
            })

        if response.session is None or response.user is None:
            raise RuntimeError("Incomplete authentication response")

        stage = "database_session"
        db = SessionLocal()
        try:
            stage = "database_checkout_and_context"
            bind_verified_actor(db, UUID(str(response.user.id)))
            stage = "actor_verification"
            actor = resolve_actor(db, response.user.id)
            stage = "session_registration"
            register_app_session(db, response.session.access_token, actor)
        except Exception:
            try:
                db.rollback()
            except Exception:
                logger.warning("login_failure stage=rollback_cleanup status=500")
            raise
        finally:
            db.close()
        return response.session

    except HTTPException as error:
        logger.warning("login_failure stage=%s status=%s", stage, error.status_code)
        raise
    except Exception as error:
        status, detail = classify_auth_failure(error, login=True)
        logger.warning("login_failure stage=%s status=%s", stage, status)
        raise HTTPException(status_code=status, detail=detail) from None
