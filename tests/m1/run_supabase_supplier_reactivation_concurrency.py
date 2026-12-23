"""Owner-run guarded Supabase test HTTP race; creates no records.

Requires explicit approval to transition an existing synthetic archived supplier.
The successful transition is committed and intentionally not silently reversed.
Alternatively, --rollback-only verifies transaction-owned operations with no
commit and leaves the original supplier unchanged; it does not prove concurrency.
Use a quiescent dedicated fixture tenant; no migration or fixture provisioning.
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplier", type=UUID, required=True)
    parser.add_argument("--actor", type=UUID, required=True)
    parser.add_argument("--session", type=UUID, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--approve-synthetic-transition", action="store_true")
    mode.add_argument("--rollback-only", action="store_true")
    args = parser.parse_args()
    if not args.approve_synthetic_transition and not args.rollback_only:
        parser.error("Explicit owner approval of the synthetic state transition is required")

    from app.database.m0_test_guard import (
        load_test_settings, verify_connection, PROJECT_URL
    )

    if args.supplier != UUID("6816ae68-ad41-4e82-bf79-e13f14b42187"):
        raise RuntimeError("Only the dedicated REV005 supplier is permitted")

    settings = load_test_settings()
    runtime_url = settings.get("M0_TEST_RUNTIME_DATABASE_URL", "")
    migrator_url = settings.get("M0_TEST_DATABASE_URL", "")

    verify_connection(runtime_url, "smb_pos_m0_runtime")
    verify_connection(migrator_url, "smb_pos_m0_migrator")

    if settings.get("SUPABASE_URL") != PROJECT_URL:
        raise RuntimeError("Unexpected test Auth project")

    if not settings.get("SUPABASE_KEY"):
        raise RuntimeError("Missing test Auth key")

    os.environ.update({
        "LOCAL_BENCHMARK_MODE": "0",
        "DATABASE_URL": runtime_url,
        "SUPABASE_URL": PROJECT_URL,
        "SUPABASE_KEY": settings["SUPABASE_KEY"],
        "SUPABASE_ADMIN_KEY": "",
        "ENVIRONMENT": "development",
        "MASTER_DATA_FINGERPRINT_SECRET": settings.get(
            "MASTER_DATA_FINGERPRINT_SECRET", ""
        ),
    })

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session, sessionmaker
    from sqlalchemy.engine import make_url
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.database.tenant_context import bind_verified_actor, tenant_session
    from app.auth.actor import resolve_actor
    from app.auth.dependencies import get_current_user
    from app.routes.suppliers import router
    from app.services.supplier_service import find_supplier

    runtime = create_engine(make_url(runtime_url).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8}, pool_pre_ping=True, pool_timeout=10, pool_recycle=300, hide_parameters=True)
    migrator = create_engine(make_url(migrator_url).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8}, pool_pre_ping=True, pool_timeout=10, pool_recycle=300, hide_parameters=True)
    try:
        from sqlalchemy import event

        def configure_transaction(connection):
            connection.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
            connection.exec_driver_sql("SET LOCAL statement_timeout = '15s'")

        event.listen(runtime, 'begin', configure_transaction)
        event.listen(migrator, 'begin', configure_transaction)

        with migrator.connect() as connection:
            if connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() != "34e5ab9c7d21":
                raise RuntimeError("Unexpected benchmark revision")
        with Session(runtime) as db:
            bind_verified_actor(db, args.actor)
            actor = resolve_actor(db, str(args.actor), args.session)
        factory = sessionmaker(
            bind=runtime,
            autoflush=False,
            autocommit=False,
        )

        with runtime.connect() as connection:
            privileges = connection.execute(text(
                "SELECT current_user, "
                "rolsuper, rolbypassrls, rolcreatedb, "
                "rolcreaterole, rolreplication, "
                "has_database_privilege(current_user, current_database(), 'CREATE'), "
                "has_schema_privilege(current_user, 'public', 'CREATE'), "
                "pg_has_role(current_user, 'smb_pos_m0_migrator', 'MEMBER') "
                "FROM pg_roles WHERE rolname = current_user"
            )).one()

            if privileges[0] != "smb_pos_m0_runtime" or any(privileges[1:]):
                raise RuntimeError("Unsafe runtime database privileges")

            connection.rollback()

        if actor.is_platform_admin:
            raise RuntimeError("Platform actors are not allowed")

        if str(actor.business_id) != "11111111-1111-4111-8111-111111111111":
            raise RuntimeError("Only synthetic Tenant A is permitted")

        with tenant_session(actor, factory) as db:
            row = find_supplier(db, actor, args.supplier)
            if (
                row.status != "archived"
                or row.name != "Synthetic REV005 Concurrency Test"
                or row.supplier_code != "SUP-000009"
                or not 1 <= row.version <= 2147483645
            ):
                raise RuntimeError("An eligible explicitly approved synthetic archived supplier is required")
            before = (row.id, row.supplier_code, row.category_id, row.version)

        def counter():
            with tenant_session(actor, sessionmaker(migrator)) as db:
                return db.execute(text("SELECT last_value FROM public.supplier_code_counters WHERE business_id=:business"),
                                  {"business": actor.business_id}).scalar_one()

        initial_counter = counter()
        if args.rollback_only:
            from fastapi import HTTPException
            from unittest.mock import patch
            from app.schemas.supplier import SupplierReactivate
            from app.services import supplier_service as service
            for scenario in ("transition-and-stale-version", "overflow", "failure"):
                with tenant_session(actor, factory) as db:
                    try:
                        db.execute(text("SET LOCAL lock_timeout = '3s'"))
                        db.execute(text("SET LOCAL statement_timeout = '10s'"))
                        row = find_supplier(db, actor, args.supplier, lock=True)
                        if (row.id, row.supplier_code, row.category_id, row.version, row.status) != (*before, "archived"):
                            raise AssertionError("Fixture changed before rollback verification")
                        if scenario == "overflow":
                            row.version = 2147483647
                            db.flush()
                        payload = SupplierReactivate(version=row.version)
                        if scenario == "failure":
                            with patch.object(service, "serialize_supplier_list_item", side_effect=RuntimeError("synthetic rollback")):
                                try:
                                    service.reactivate_supplier_in_transaction(db, row.id, payload, actor)
                                except RuntimeError as error:
                                    if str(error) != "synthetic rollback":
                                        raise
                                else:
                                    raise AssertionError("Failure injection did not execute")
                        else:
                            if scenario == "transition-and-stale-version":
                                result = service.reactivate_supplier_in_transaction(db, row.id, payload, actor)
                                if (result["status"], result["version"], result["supplier_code"]) != ("active", before[3] + 1, before[1]):
                                    raise AssertionError("Unexpected transition")
                            try:
                                service.reactivate_supplier_in_transaction(db, row.id, payload, actor)
                            except HTTPException as error:
                                if error.status_code != 409:
                                    raise
                            else:
                                raise AssertionError("Expected stale-version/overflow conflict")
                    finally:
                        db.rollback()
                with tenant_session(actor, factory) as db:
                    row = find_supplier(db, actor, args.supplier)
                    if (row.id, row.supplier_code, row.category_id, row.version, row.status) != (*before, "archived"):
                        raise AssertionError("Rollback did not restore original supplier")
                if counter() != initial_counter:
                    raise AssertionError("Supplier counter changed")
            print("PASS: rollback-contained transition, stale version, overflow, failure rollback; original supplier/counter unchanged. Concurrency NOT RUN.")
            return
        app = FastAPI()
        app.include_router(router)
        # Test identity injection only: actual mutation revalidates actor,
        # epoch, role and permission against the non-owner runtime database.
        app.dependency_overrides[get_current_user] = lambda: actor
        barrier = Barrier(2)

        def compete():
            with TestClient(app) as client:
                barrier.wait(timeout=10)
                return client.patch(f"/suppliers/{args.supplier}/reactivate",
                                    json={"version": before[3]}).status_code

        from unittest.mock import patch
        from app.services import supplier_service

        def guarded_mutation_session(current_actor):
            if current_actor != actor:
                raise RuntimeError("Unexpected mutation actor")
            return tenant_session(current_actor, factory)

        with patch.object(
            supplier_service,
            "tenant_session",
            side_effect=guarded_mutation_session,
        ):
            with ThreadPoolExecutor(max_workers=2) as workers:
                statuses = sorted(workers.map(lambda _: compete(), range(2)))
        if statuses != [200, 409]:
            raise AssertionError("Expected exactly one HTTP 200 and one HTTP 409")
        with tenant_session(actor, factory) as db:
            row = find_supplier(db, actor, args.supplier)
            if (row.id, row.supplier_code, row.category_id, row.version, row.status) != (*before[:3], before[3] + 1, "active"):
                raise AssertionError("Supplier identity/category/version transition mismatch")
        if counter() != initial_counter:
            raise AssertionError("Supplier counter changed during reactivation")
        # Boundary/failure fixtures are transaction-local and always rolled back.
        from fastapi import HTTPException
        from unittest.mock import patch
        from app.schemas.supplier import SupplierReactivate
        from app.services import supplier_service as service
        for overflow in (True, False):
            with tenant_session(actor, factory) as db:
                try:
                    row = find_supplier(db, actor, args.supplier, lock=True)
                    row.status = "archived"
                    row.version = 2147483647 if overflow else before[3] + 1
                    db.flush()
                    version = row.version
                    if overflow:
                        try:
                            service.reactivate_supplier_in_transaction(db, row.id, SupplierReactivate(version=version), actor)
                        except HTTPException as error:
                            if error.status_code != 409:
                                raise
                        else:
                            raise AssertionError("Overflow was not rejected")
                    else:
                        with patch.object(service, "serialize_supplier_list_item", side_effect=RuntimeError("synthetic rollback")):
                            try:
                                service.reactivate_supplier_in_transaction(db, row.id, SupplierReactivate(version=version), actor)
                            except RuntimeError as error:
                                if str(error) != "synthetic rollback":
                                    raise
                            else:
                                raise AssertionError("Rollback injection did not execute")
                finally:
                    db.rollback()
            with tenant_session(actor, factory) as db:
                row = find_supplier(db, actor, args.supplier)
                if (row.status, row.version, row.supplier_code, row.category_id) != ("active", before[3] + 1, before[1], before[2]):
                    raise AssertionError("Rollback failed to preserve committed state")
            if counter() != initial_counter:
                raise AssertionError("Counter changed during rollback checks")
        print("PASS: HTTP 200/409 race; one version increment; identity/category/counter unchanged. No records created.")
    finally:
        runtime.dispose()
        migrator.dispose()


if __name__ == "__main__":
    main()
