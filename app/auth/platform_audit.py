"""Append-only platform route access event recorded before privileged work."""

from uuid import uuid4

from fastapi import Request
from sqlalchemy import text

from app.database.connection import SessionLocal


def record_platform_access(actor_id, request: Request) -> None:
    route = request.scope.get("route")
    template = getattr(route, "path", "")
    operation = f"{request.method} {template}"
    if not template.startswith("/businesses") or len(operation) > 120:
        raise RuntimeError("Unexpected platform operation")
    target = request.path_params.get("business_id")
    db = SessionLocal()
    try:
        db.execute(text("""
            INSERT INTO public.platform_admin_access_events
                (id, actor_id, operation, target_business_id)
            VALUES (:id, :actor_id, :operation, :target_business_id)
        """), {"id": uuid4(), "actor_id": actor_id,
               "operation": operation, "target_business_id": target})
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
