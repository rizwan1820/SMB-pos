"""Tenant employee invitation, seat reservation and activation."""

import os
from contextlib import closing
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.auth.actor import Actor
from app.auth.admin_policy import audit_admin, lock_tenant_and_authorize, role_grants
from app.auth.session_revocation import is_revoked
from app.auth.supabase_auth import new_admin_auth_client, new_auth_client
from app.database.connection import SessionLocal
from app.database.tenant_context import bind_derived_business, bind_verified_actor, tenant_session
from app.models.business import Business
from app.models.employee_invitation import EmployeeInvitation
from app.models.profile import Profile
from app.models.role import Role


PENDING = ("reserved", "dispatching", "sent", "needs_reconciliation", "activating")


def _redirect_base() -> str:
    value = os.getenv("INVITE_REDIRECT_URL", "")
    parsed = urlsplit(value)
    frontend = urlsplit(os.getenv("FRONTEND_URL", "http://localhost:3000"))
    if (not value or parsed.path != "/accept-invite" or parsed.query or parsed.fragment or
            (parsed.scheme, parsed.netloc) != (frontend.scheme, frontend.netloc) or
            (parsed.scheme != "https" and not (parsed.scheme == "http" and
              parsed.hostname == "localhost" and parsed.port == 3000))):
        raise HTTPException(status_code=503, detail="Invitations unavailable")
    return value


def _provider_configured() -> str:
    if not os.getenv("SUPABASE_ADMIN_KEY"):
        raise HTTPException(status_code=503, detail="Invitations unavailable")
    return _redirect_base()


def _seat_counts(db, business_id) -> tuple[int | None, int, int]:
    active = select(func.count(Profile.id)).where(
        Profile.business_id == business_id, Profile.status == "active",
        Profile.is_platform_admin.is_(False)).scalar_subquery()
    pending = select(func.count(EmployeeInvitation.id)).where(
        EmployeeInvitation.business_id == business_id,
        EmployeeInvitation.status.in_(PENDING),
        EmployeeInvitation.reserved_until > datetime.now(timezone.utc)).scalar_subquery()
    cap, active, pending = db.execute(
        select(Business.seat_cap, active, pending).where(Business.id == business_id)
    ).one()
    return cap, active, pending


def seat_summary(actor) -> dict:
    with tenant_session(actor) as db:
        return seat_summary_in_transaction(db, actor)


def seat_summary_in_transaction(db, actor):
    cap, active, pending = _seat_counts(db, actor.business_id)
    invitations = db.execute(select(EmployeeInvitation)
        .where(EmployeeInvitation.business_id == actor.business_id,
               EmployeeInvitation.status != "active")
        .order_by(EmployeeInvitation.created_at.desc()).limit(50)).scalars().all()
    return {"cap": cap, "active": active, "pending": pending,
            "available": max(cap - active - pending, 0) if cap is not None else 0,
            "invitations": [_public(invitation) for invitation in invitations]}


def _public(invitation: EmployeeInvitation) -> dict:
    return {"id": invitation.id, "name": invitation.name, "email": invitation.email,
            "role_id": invitation.role_id, "status": invitation.status,
            "reserved_until": invitation.reserved_until}


def _expire_old(db, business_id) -> None:
    db.execute(update(EmployeeInvitation).where(
        EmployeeInvitation.business_id == business_id,
        EmployeeInvitation.status.in_(PENDING),
        EmployeeInvitation.reserved_until <= datetime.now(timezone.utc))
        .values(status="expired"))


def _check_role(db, actor, actor_role, actor_grants, role_id) -> Role:
    role = db.execute(select(Role).where(Role.id == role_id,
                                         Role.business_id == actor.business_id)).scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if not actor_role.is_owner and (role.is_owner or
                                   not role_grants(db, actor.business_id, role.id) <= actor_grants):
        raise HTTPException(status_code=403, detail="Role exceeds authority")
    return role


def invite_employee(payload, actor) -> dict:
    redirect = _provider_configured()
    email = str(payload.email).strip().lower()
    name = f"{payload.first_name.strip()} {payload.last_name.strip()}"
    db = tenant_session(actor)
    try:
        _, actor_role, grants = lock_tenant_and_authorize(db, actor, "users.invite")
        _check_role(db, actor, actor_role, grants, payload.role_id)
        _expire_old(db, actor.business_id)
        cap, active, pending = _seat_counts(db, actor.business_id)
        if cap is None:
            raise HTTPException(status_code=403, detail="Seat capacity is not configured")
        if active + pending >= cap:
            raise HTTPException(status_code=409, detail="No employee seats available")
        if db.execute(select(Profile.id).where(Profile.business_id == actor.business_id,
                          func.lower(Profile.email) == email)).first():
            raise HTTPException(status_code=409, detail="Employee already exists")
        invitation = EmployeeInvitation(
            id=uuid4(), business_id=actor.business_id, invited_by=actor.id,
            role_id=payload.role_id, email=email, name=name,
            phone=payload.phone or None, designation=payload.designation or None,
            address=payload.address or None, status="dispatching",
            reserved_until=datetime.now(timezone.utc) + timedelta(hours=24),
        )
        db.add(invitation)
        db.flush()
        audit_admin(db, actor, "user.invitation_reserved", invitation.id,
                    {"role_id": str(payload.role_id), "seat_cap": cap})
        db.commit()
        invitation_id = invitation.id
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Invitation already pending") from None
    finally:
        db.close()

    # External provider call is outside the committed reservation transaction.
    try:
        with closing(new_admin_auth_client().auth) as auth:
            result = auth.admin.invite_user_by_email(email, {
                "redirect_to": f"{redirect}?invite={invitation_id}",
                "data": {"smb_pos_invitation_id": str(invitation_id)},
            })
        provider_user = result.user
        if (provider_user is None or str(provider_user.email or "").lower() != email):
            raise RuntimeError("Provider invitation identity mismatch")
        provider_id = UUID(str(provider_user.id))
    except Exception:
        _mark_reconciliation(actor, invitation_id)
        raise HTTPException(status_code=503,
                            detail="Invitation pending reconciliation; do not resend") from None

    db = tenant_session(actor)
    try:
        lock_tenant_and_authorize(db, actor, "users.invite")
        invitation = db.execute(select(EmployeeInvitation).where(
            EmployeeInvitation.id == invitation_id,
            EmployeeInvitation.business_id == actor.business_id).with_for_update()).scalar_one()
        if invitation.status != "dispatching" or invitation.reserved_until <= datetime.now(timezone.utc):
            raise HTTPException(status_code=409, detail="Invitation requires reconciliation")
        invitation.auth_user_id = provider_id
        invitation.status = "sent"
        audit_admin(db, actor, "user.invitation_sent", invitation.id, {"role_id": str(invitation.role_id)})
        db.commit()
        return _public(invitation)
    finally:
        db.close()


def _mark_reconciliation(actor, invitation_id) -> None:
    db = tenant_session(actor)
    try:
        db.execute(update(EmployeeInvitation).where(
            EmployeeInvitation.id == invitation_id,
            EmployeeInvitation.business_id == actor.business_id,
            EmployeeInvitation.status == "dispatching").values(status="needs_reconciliation"))
        db.commit()
    finally:
        db.close()


def reconcile_invitation(invitation_id, actor) -> dict:
    _provider_configured()
    db = tenant_session(actor)
    try:
        lock_tenant_and_authorize(db, actor, "users.invite")
        invitation = db.execute(select(EmployeeInvitation).where(
            EmployeeInvitation.id == invitation_id,
            EmployeeInvitation.business_id == actor.business_id)).scalar_one_or_none()
        if invitation is None:
            raise HTTPException(status_code=404, detail="Invitation not found")
        if invitation.status not in ("dispatching", "needs_reconciliation"):
            return _public(invitation)
        expected_email = invitation.email
    finally:
        db.close()
    matches = []
    try:
        with closing(new_admin_auth_client().auth) as auth:
            for page in range(1, 21):
                users = auth.admin.list_users(page=page, per_page=100)
                matches.extend(user for user in users if
                    str(user.email or "").lower() == expected_email and
                    (user.user_metadata or {}).get("smb_pos_invitation_id") == str(invitation_id))
                if len(users) < 100:
                    break
            else:
                raise RuntimeError("Provider lookup exceeded safe page bound")
    except Exception:
        raise HTTPException(status_code=503, detail="Invitation reconciliation unavailable") from None
    if len(matches) != 1:
        raise HTTPException(status_code=409, detail="Invitation needs manual provider review")
    db = tenant_session(actor)
    try:
        lock_tenant_and_authorize(db, actor, "users.invite")
        invitation = db.execute(select(EmployeeInvitation).where(
            EmployeeInvitation.id == invitation_id,
            EmployeeInvitation.business_id == actor.business_id).with_for_update()).scalar_one()
        if invitation.status not in ("dispatching", "needs_reconciliation"):
            return _public(invitation)
        if invitation.reserved_until <= datetime.now(timezone.utc):
            invitation.status = "expired"
        else:
            invitation.auth_user_id = UUID(str(matches[0].id))
            invitation.status = "sent"
        audit_admin(db, actor, "user.invitation_reconciled", invitation.id,
                    {"status": invitation.status})
        db.commit()
        return _public(invitation)
    finally:
        db.close()


def _verified_invitation(db, invitation_id, user_id, email, allowed_status):
    bind_verified_actor(db, user_id)
    business_id = db.execute(select(EmployeeInvitation.business_id).where(
        EmployeeInvitation.id == invitation_id,
        EmployeeInvitation.auth_user_id == user_id)).scalar_one_or_none()
    if business_id is None:
        raise HTTPException(status_code=403, detail="Invitation unavailable")
    bind_derived_business(db, business_id)
    db.execute(select(Business.id).where(Business.id == business_id).with_for_update()).one()
    invitation = db.execute(select(EmployeeInvitation).where(
        EmployeeInvitation.id == invitation_id,
        EmployeeInvitation.business_id == business_id,
        EmployeeInvitation.auth_user_id == user_id).with_for_update()).scalar_one_or_none()
    if invitation is None or invitation.email != email:
        raise HTTPException(status_code=403, detail="Invitation unavailable")
    if invitation.status != allowed_status or invitation.reserved_until <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Invitation expired or unavailable")
    return invitation


def _check_activation_capacity(db, invitation) -> None:
    cap, active, pending = _seat_counts(db, invitation.business_id)
    if cap is None or active + pending > cap:
        raise HTTPException(status_code=409, detail="Seat capacity unavailable")
    inviter = db.execute(select(Profile).where(Profile.id == invitation.invited_by,
                                              Profile.business_id == invitation.business_id,
                                              Profile.status == "active")).scalar_one_or_none()
    role = db.execute(select(Role).where(Role.id == invitation.role_id,
                                         Role.business_id == invitation.business_id)).scalar_one_or_none()
    if inviter is None or role is None:
        raise HTTPException(status_code=403, detail="Invitation authority unavailable")
    inviter_role = db.execute(select(Role).where(Role.id == inviter.role_id,
                                                 Role.business_id == invitation.business_id)).scalar_one_or_none()
    grants = role_grants(db, invitation.business_id, inviter.role_id)
    if (inviter_role is None or "users.invite" not in grants or
            (not inviter_role.is_owner and (role.is_owner or
                                            not role_grants(db, invitation.business_id, role.id) <= grants))):
        raise HTTPException(status_code=403, detail="Invitation authority unavailable")


def activate_invitation(payload) -> dict:
    if is_revoked(payload.access_token):
        raise HTTPException(status_code=401, detail="Session revoked")
    try:
        with closing(new_auth_client().auth) as auth:
            verified = auth.get_user(payload.access_token)
        user = verified.user if verified else None
        if user is None or not user.email:
            raise ValueError("Provider identity unavailable")
        user_id = UUID(str(user.id))
        email = str(user.email).lower()
    except Exception:
        raise HTTPException(status_code=401, detail="Invitation authentication unavailable") from None
    db = SessionLocal()
    try:
        invitation = _verified_invitation(db, payload.invitation_id, user_id, email, "sent")
        _check_activation_capacity(db, invitation)
        claim = uuid4()
        invitation.status = "activating"
        invitation.activation_claim = claim
        db.commit()
    finally:
        db.close()
    try:
        with closing(new_auth_client().auth) as auth:
            session = auth.set_session(payload.access_token, payload.refresh_token)
            if session.user is None or UUID(str(session.user.id)) != user_id:
                raise ValueError("Invitation session mismatch")
            auth.update_user({"password": payload.password})
    except Exception:
        raise HTTPException(status_code=503, detail="Password setup uncertain; verify by signing in to complete activation") from None
    return _finalize_activation(payload.invitation_id, user_id, email, claim)


def complete_activation(payload) -> dict:
    """Reconcile an uncertain password update by proving provider login."""
    try:
        with closing(new_auth_client().auth) as auth:
            response = auth.sign_in_with_password({"email": str(payload.email),
                                                   "password": payload.password})
        if response.user is None or str(response.user.email or "").lower() != str(payload.email).lower():
            raise ValueError("Provider identity mismatch")
        user_id = UUID(str(response.user.id))
    except Exception:
        raise HTTPException(status_code=401, detail="Password is not yet confirmed by authentication provider") from None
    return _finalize_activation(payload.invitation_id, user_id, str(payload.email).lower(), None)


def _finalize_activation(invitation_id, user_id, email, expected_claim) -> dict:
    db = SessionLocal()
    try:
        invitation = _verified_invitation(db, invitation_id, user_id, email, "activating")
        if invitation.activation_claim is None or (expected_claim is not None and
                                                   invitation.activation_claim != expected_claim):
            raise HTTPException(status_code=409, detail="Activation claim changed")
        _check_activation_capacity(db, invitation)
        if db.execute(select(Profile.id).where(Profile.id == user_id)).first():
            raise HTTPException(status_code=409, detail="Membership already exists")
        profile = Profile(id=user_id, business_id=invitation.business_id,
                          role_id=invitation.role_id, name=invitation.name,
                          email=invitation.email, phone=invitation.phone,
                          designation=invitation.designation, address=invitation.address,
                          status="active", is_platform_admin=False)
        db.add(profile)
        db.flush()
        invitation.status = "active"
        audit_admin(db, Actor(user_id, profile.name, profile.business_id, profile.role_id,
                              "active", False, datetime.now(timezone.utc)),
                    "user.invitation_activated", user_id, {"invitation_id": str(invitation.id)})
        db.commit()
        return {"message": "Employee activated; sign in with the new password"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Membership conflict") from None
    finally:
        db.close()
