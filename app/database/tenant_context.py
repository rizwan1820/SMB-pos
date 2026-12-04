"""Bind verified identity and tenant to the current PostgreSQL transaction.

The caller owns transaction commit/rollback. Never call these helpers with
request-supplied identifiers or reuse the session after its transaction ends.
"""

from uuid import UUID

from sqlalchemy import event, text
from sqlalchemy.orm import Session


def bind_verified_actor(db: Session, verified_auth_user_id: UUID) -> None:
    """Bootstrap only after Supabase has verified this user's token."""
    if not isinstance(verified_auth_user_id, UUID):
        raise TypeError("Verified actor ID is required")
    db.execute(text("SELECT set_config('app.actor_id', :actor_id, true)"),
               {"actor_id": str(verified_auth_user_id)})


def bind_derived_business(db: Session, business_id: UUID) -> None:
    """Bind the active business derived from the protected profile lookup."""
    if not isinstance(business_id, UUID):
        raise TypeError("Derived business ID is required")
    db.execute(text("SELECT set_config('app.business_id', :business_id, true)"),
               {"business_id": str(business_id)})


def tenant_session(actor, session_factory=None) -> Session:
    """Open a service session that binds this verified actor on every transaction.

    Existing writers may commit and then refresh within one service call. The
    per-session hook rebinds transaction-local context before that later SQL.
    Callers must still close the session and preserve operation atomicity.
    """
    from app.auth.actor import Actor
    if not isinstance(actor, Actor):
        raise TypeError("Verified actor is required for tenant session")
    if actor.is_platform_admin:
        raise PermissionError("Platform actor cannot use ordinary tenant session")
    if session_factory is None:
        from app.database.connection import SessionLocal
        session_factory = SessionLocal
    db = session_factory()

    def bind_on_begin(session, transaction, connection):
        connection.execute(text("SELECT set_config('app.actor_id', :actor_id, true)"),
                           {"actor_id": str(actor.id)})
        connection.execute(text("SELECT set_config('app.business_id', :business_id, true)"),
                           {"business_id": str(actor.business_id)})

    event.listen(db, "after_begin", bind_on_begin)
    return db
