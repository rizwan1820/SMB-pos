"""Guarded synthetic customer ID-swap regression on SMB-POS-TEST."""

import os
import sys
from types import ModuleType, SimpleNamespace
from uuid import UUID

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS
from migrations.versions.c83d4e5f6071_enforce_tenant_rls import revision as NEW_HEAD


CUSTOMERS = (
    (UUID("11111111-1111-4111-8111-111111111114"), "M1 Synthetic Customer A", ACCOUNTS[0][2]),
    (UUID("22222222-2222-4222-8222-222222222224"), "M1 Synthetic Customer B", ACCOUNTS[1][2]),
)


def main() -> None:
    settings = load_test_settings()
    migration_url = settings.get("M0_TEST_DATABASE_URL", "")
    runtime_url = settings.get("M0_TEST_RUNTIME_DATABASE_URL", "")
    verify_connection(migration_url, "smb_pos_m0_migrator")
    verify_connection(runtime_url, "smb_pos_m0_runtime")
    migrator = create_engine(make_url(migration_url).set(drivername="postgresql+psycopg"),
                             connect_args={"sslmode": "require", "connect_timeout": 8})
    runtime = create_engine(make_url(runtime_url).set(drivername="postgresql+psycopg"),
                            connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with migrator.begin() as conn:
            identity = conn.execute(text("SELECT current_database(), current_user")).one()
            if tuple(identity) != ("postgres", "smb_pos_m0_migrator"):
                raise RuntimeError("Disposable target mismatch")
            revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()
            if revision != NEW_HEAD:
                raise RuntimeError("Unexpected test schema revision")
            for customer_id, name, business_id in CUSTOMERS:
                business = conn.execute(text("SELECT status FROM public.businesses WHERE id=:id"),
                                        {"id": business_id}).scalar_one_or_none()
                if business != "active":
                    raise RuntimeError("Synthetic business unavailable")
                existing = conn.execute(text("SELECT name, business_id FROM public.customers WHERE id=:id"),
                                        {"id": customer_id}).one_or_none()
                if existing is None:
                    conn.execute(text("""INSERT INTO public.customers (id, name, business_id, status)
                        VALUES (:id, :name, :business_id, 'active')"""),
                        {"id": customer_id, "name": name, "business_id": business_id})
                elif tuple(existing) != (name, business_id):
                    raise RuntimeError("Synthetic customer ID conflict")
        with runtime.connect() as conn:
            for customer_id, name, business_id in CUSTOMERS:
                conn.execute(text("SET TRANSACTION READ ONLY"))
                actor_id = next(profile_id for profile_id, _, actor_business, _ in ACCOUNTS
                                if actor_business == business_id)
                conn.execute(text("SELECT set_config('app.actor_id', :actor_id, true)"),
                             {"actor_id": str(actor_id)})
                conn.execute(text("SELECT set_config('app.business_id', :business_id, true)"),
                             {"business_id": str(business_id)})
                row = conn.execute(text("SELECT name, business_id FROM public.customers WHERE id=:id"),
                                   {"id": customer_id}).one()
                if tuple(row) != (name, business_id):
                    raise RuntimeError("Runtime fixture mismatch")
                conn.rollback()

        # Override only identity resolution; route and service queries use the real runtime role.
        os.environ["DATABASE_URL"] = runtime_url
        os.environ["SUPABASE_URL"] = PROJECT_URL
        auth_module = ModuleType("app.auth.supabase_auth")
        auth_module.supabase = SimpleNamespace()
        auth_module.new_auth_client = lambda: SimpleNamespace(auth=SimpleNamespace())
        sys.modules["app.auth.supabase_auth"] = auth_module
        from app.auth.actor import resolve_actor
        from app.database.tenant_context import bind_verified_actor
        from app.database.tenant_context import tenant_session
        from app.auth.dependencies import get_current_user
        from app.routes import customers
        from app.services import customer_service

        original_tenant_session = customer_service.tenant_session
        customer_service.tenant_session = lambda actor: tenant_session(actor, sessionmaker(bind=runtime))
        app = FastAPI()
        app.include_router(customers.router)
        try:
            with TestClient(app) as client:
                for index, (profile_id, _, business_id, _) in enumerate(ACCOUNTS):
                    with Session(runtime) as db:
                        db.execute(text("SET TRANSACTION READ ONLY"))
                        bind_verified_actor(db, profile_id)
                        actor = resolve_actor(db, profile_id)
                        if actor.business_id != business_id:
                            raise RuntimeError("Actor business mismatch")
                        db.rollback()
                    app.dependency_overrides[get_current_user] = lambda actor=actor: actor
                    own = CUSTOMERS[index]
                    other = CUSTOMERS[1 - index]
                    for path in (f"/customers/{own[0]}", f"/customers/{own[0]}/profile"):
                        response = client.get(path)
                        if response.status_code != 200 or str(own[0]) not in response.text:
                            raise RuntimeError("Own-tenant direct read failed")
                    for path in (f"/customers/{other[0]}", f"/customers/{other[0]}/profile"):
                        response = client.get(path)
                        if response.status_code != 404 or str(other[0]) in response.text:
                            raise RuntimeError("Cross-tenant direct read exposed data")
                    response = client.get("/customers", params={"search": other[1]})
                    if response.status_code != 200 or response.json() != []:
                        raise RuntimeError("Cross-tenant search exposed data")
                    response = client.get("/customers", params={"business_id": str(other[2])})
                    if response.status_code != 200 or [row["id"] for row in response.json()] != [str(own[0])]:
                        raise RuntimeError("Client-supplied tenant selected another business")
        finally:
            customer_service.tenant_session = original_tenant_session
        print("PASS: own reads 200, sibling IDs 404, sibling search empty, forged tenant selector ignored")
    finally:
        runtime.dispose()
        migrator.dispose()


if __name__ == "__main__":
    main()
