"""Durable denial of access JWTs after request-specific logout."""

import base64
import binascii
import hashlib
import json
from contextlib import closing
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy import insert, literal, select
from uuid import UUID

from app.database.connection import SessionLocal
from app.auth.supabase_auth import new_auth_client
from app.models.app_session import AppSession
from app.models.profile import Profile


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_claims(token: str) -> dict:
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
        if not isinstance(claims, dict):
            raise ValueError("Invalid claims")
        return claims
    except (IndexError, ValueError, TypeError, binascii.Error):
        raise HTTPException(status_code=401, detail="Invalid authentication") from None


def token_expiry(token: str) -> datetime:
    try:
        expiry = token_claims(token)["exp"]
        if isinstance(expiry, bool) or not isinstance(expiry, int):
            raise ValueError("Invalid expiry")
        result = datetime.fromtimestamp(expiry, tz=timezone.utc)
    except (KeyError, ValueError, TypeError, OverflowError):
        raise HTTPException(status_code=401, detail="Invalid authentication") from None
    if result <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Expired authentication")
    return result


def verified_session_id(token: str) -> UUID:
    try:
        return UUID(token_claims(token)["session_id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Session unavailable") from None


def register_app_session(db, token: str, actor) -> None:
    session_id = verified_session_id(token)
    registration = insert(AppSession).from_select(
        ["session_id", "business_id", "profile_id", "epoch"],
        select(literal(session_id, type_=AppSession.session_id.type), Profile.business_id,
               Profile.id, Profile.session_epoch).where(
            Profile.id == actor.id, Profile.business_id == actor.business_id,
            Profile.role_id == actor.role_id, Profile.status == "active"),
    ).returning(AppSession.session_id)
    if db.execute(registration).scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Account unavailable")
    db.commit()


def require_active_app_session(db, token: str, actor) -> None:
    session_id = verified_session_id(token)
    row = db.execute(select(AppSession.epoch, Profile.session_epoch)
                     .join(Profile, (Profile.id == AppSession.profile_id) &
                           (Profile.business_id == AppSession.business_id))
                     .where(AppSession.session_id == session_id,
                            AppSession.profile_id == actor.id,
                            AppSession.business_id == actor.business_id)).one_or_none()
    if row is None or row[0] != row[1]:
        raise HTTPException(status_code=401, detail="Session revoked")


def is_revoked(token: str) -> bool:
    db = SessionLocal()
    try:
        return db.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM public.revoked_access_tokens
                WHERE token_hash = :digest AND expires_at > now()
            )
        """), {"digest": token_hash(token)}).scalar_one()
    finally:
        db.close()


def record_revocation(token: str, actor_id) -> None:
    expires_at = token_expiry(token)
    db = SessionLocal()
    try:
        db.execute(text("""
            INSERT INTO public.revoked_access_tokens (token_hash, actor_id, expires_at)
            VALUES (:digest, :actor_id, :expires_at)
            ON CONFLICT (token_hash) DO NOTHING
        """), {"digest": token_hash(token), "actor_id": actor_id, "expires_at": expires_at})
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def revoke_request_session(access_token: str | None, refresh_token: str | None) -> None:
    if not access_token and not refresh_token:
        raise HTTPException(status_code=401, detail="Missing authentication token")
    already_revoked = bool(access_token and is_revoked(access_token))
    if already_revoked and not refresh_token:
        raise HTTPException(status_code=401, detail="Session unavailable")
    with closing(new_auth_client().auth) as auth:
        current_token = access_token
        try:
            if not access_token or already_revoked:
                raise ValueError("Access token unavailable")
            response = auth.get_user(access_token)
            user = response.user if response else None
        except Exception:
            if not refresh_token:
                raise HTTPException(status_code=401, detail="Session unavailable") from None
            if access_token:
                try:
                    expiry = datetime.fromtimestamp(token_claims(access_token)["exp"], tz=timezone.utc)
                    original_session = token_claims(access_token)["session_id"]
                except (KeyError, TypeError, ValueError, OverflowError, HTTPException):
                    raise HTTPException(status_code=401, detail="Session unavailable") from None
                if expiry > datetime.now(timezone.utc) or not isinstance(original_session, str):
                    raise HTTPException(status_code=401, detail="Session unavailable")
            try:
                refreshed = auth.refresh_session(refresh_token)
                user = refreshed.user
                current_token = refreshed.session.access_token
                if access_token and token_claims(current_token).get("session_id") != original_session:
                    raise HTTPException(status_code=401, detail="Session mismatch")
            except Exception:
                raise HTTPException(status_code=401, detail="Session unavailable") from None
        if user is None or not current_token:
            raise HTTPException(status_code=401, detail="Session unavailable")
        token_expiry(current_token)
        try:
            auth.admin.sign_out(current_token, "local")
        except Exception:
            raise HTTPException(status_code=503, detail="Session revocation unavailable") from None
        record_revocation(current_token, user.id)
