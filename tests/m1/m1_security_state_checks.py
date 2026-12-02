"""Exercise security-history writes only on the guarded SMB-POS-TEST role."""

import base64
import json
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone
from types import ModuleType, SimpleNamespace
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection
from tests.m1.m1_guarded_security_migrate import NEW_HEAD


def main() -> None:
    settings = load_test_settings()
    migration_url = settings["M0_TEST_DATABASE_URL"]
    runtime_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migration_url, "smb_pos_m0_migrator")
    verify_connection(runtime_url, "smb_pos_m0_runtime")
    migrator = create_engine(make_url(migration_url).set(drivername="postgresql+psycopg"),
                             connect_args={"sslmode": "require", "connect_timeout": 8})
    runtime = create_engine(make_url(runtime_url).set(drivername="postgresql+psycopg"),
                            connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with migrator.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != NEW_HEAD:
                raise RuntimeError("Security revision mismatch")
            conn.rollback()
        os.environ["DATABASE_URL"] = runtime_url
        os.environ["SUPABASE_URL"] = PROJECT_URL
        auth_module = ModuleType("app.auth.supabase_auth")
        auth_module.new_auth_client = lambda: SimpleNamespace(auth=SimpleNamespace())
        sys.modules["app.auth.supabase_auth"] = auth_module
        from app.auth import platform_audit, session_revocation

        session_revocation.SessionLocal = lambda: Session(runtime)
        platform_audit.SessionLocal = lambda: Session(runtime)
        exp = int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp())
        payload = base64.urlsafe_b64encode(json.dumps({"exp": exp}).encode()).decode().rstrip("=")
        synthetic_token = f"synthetic.{payload}.{secrets.token_urlsafe(24)}"
        actor_id = UUID("19d25072-43bb-45af-89d2-fc4f63065f0c")
        with migrator.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            before_audit_count = conn.execute(text("""
                SELECT count(*) FROM public.platform_admin_access_events
                WHERE actor_id=:actor_id AND operation='GET /businesses/{business_id}'
                  AND target_business_id=:business_id
            """), {"actor_id": actor_id,
                   "business_id": UUID("11111111-1111-4111-8111-111111111111")}).scalar_one()
            conn.rollback()
        if session_revocation.is_revoked(synthetic_token):
            raise RuntimeError("Unexpected pre-existing synthetic token hash")
        session_revocation.record_revocation(synthetic_token, actor_id)
        if not session_revocation.is_revoked(synthetic_token):
            raise RuntimeError("Runtime revocation lookup failed")
        request = SimpleNamespace(method="GET", scope={"route": SimpleNamespace(path="/businesses/{business_id}")},
                                  path_params={"business_id": "11111111-1111-4111-8111-111111111111"})
        platform_audit.record_platform_access(actor_id, request)
        with migrator.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            revoked = conn.execute(text("""
                SELECT actor_id, length(token_hash) FROM public.revoked_access_tokens
                WHERE token_hash=:digest
            """), {"digest": session_revocation.token_hash(synthetic_token)}).one()
            if tuple(revoked) != (actor_id, 64):
                raise RuntimeError("Revocation record mismatch")
            audit_count = conn.execute(text("""
                SELECT count(*) FROM public.platform_admin_access_events
                WHERE actor_id=:actor_id AND operation='GET /businesses/{business_id}'
                  AND target_business_id=:business_id
            """), {"actor_id": actor_id,
                   "business_id": UUID("11111111-1111-4111-8111-111111111111")}).scalar_one()
            if audit_count != before_audit_count + 1:
                raise RuntimeError("New platform audit record missing")
            conn.rollback()
        # Exercise the trigger on a synthetic row. The attempted mutation must roll back.
        with migrator.connect() as conn:
            audit_id = conn.execute(text("""
                SELECT id FROM public.platform_admin_access_events
                WHERE actor_id=:actor_id AND operation='GET /businesses/{business_id}'
                ORDER BY created_at DESC LIMIT 1
            """), {"actor_id": actor_id}).scalar_one()
            for statement in (
                "UPDATE public.platform_admin_access_events SET operation=operation WHERE id=:id",
                "DELETE FROM public.platform_admin_access_events WHERE id=:id",
            ):
                try:
                    conn.execute(text(statement), {"id": audit_id})
                except DBAPIError as exc:
                    conn.rollback()
                    if getattr(exc.orig, "sqlstate", None) != "P0001" or "Security history is append-only" not in str(exc.orig):
                        raise RuntimeError("Audit mutation failed for an unexpected reason") from None
                else:
                    conn.rollback()
                    raise RuntimeError("Append-only platform audit mutation was accepted")
        print("PASS: runtime token hash lookup and platform audit INSERT; synthetic audit UPDATE/DELETE rejected by trigger")
    finally:
        runtime.dispose()
        migrator.dispose()


if __name__ == "__main__":
    main()
