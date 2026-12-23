from tests.m1.rev005_runner_safety import secure_password
import os
import json
import logging
from collections import Counter
from time import perf_counter
from unittest.mock import patch
from uuid import UUID

from sqlalchemy import event
from app.database.m0_test_guard import (
    PROJECT_URL, load_test_settings, verify_connection
)
from tests.m1.m1_performance_probe import Timings

STAGE = "configuration"
TENANT = "11111111-1111-4111-8111-111111111111"
SUPPLIER = "6816ae68-ad41-4e82-bf79-e13f14b42187"


def main():
    global STAGE

    settings = load_test_settings()
    runtime_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]

    verify_connection(runtime_url, "smb_pos_m0_runtime")

    if settings.get("SUPABASE_URL") != PROJECT_URL:
        raise RuntimeError("Unexpected Auth project")

    if not settings.get("SUPABASE_KEY"):
        raise RuntimeError("Missing test Auth key")

    os.environ.update({
        "LOCAL_BENCHMARK_MODE": "0",
        "DATABASE_URL": runtime_url,
        "SUPABASE_URL": PROJECT_URL,
        "SUPABASE_KEY": settings["SUPABASE_KEY"],
        "SUPABASE_ADMIN_KEY": "",
        "ENVIRONMENT": "development",
        "MASTER_DATA_FINGERPRINT_SECRET":
            settings.get("MASTER_DATA_FINGERPRINT_SECRET", ""),
    })

    logging.disable(logging.CRITICAL)

    STAGE = "application imports"

    from fastapi.testclient import TestClient
    from app.main import app
    from app.database.connection import engine
    from app.auth import dependencies
    from app.services import supplier_service
    from app.services import supplier_category_service

    timings = Timings()
    counts = Counter()
    sql_started = {}
    sql_elapsed = []

    @event.listens_for(engine, "begin")
    def readonly(conn):
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        conn.exec_driver_sql("SET LOCAL statement_timeout = '15s'")
        conn.exec_driver_sql("SET LOCAL lock_timeout = '5s'")

    @event.listens_for(engine, "checkout")
    def checkout(*args):
        counts["checkout"] += 1

    @event.listens_for(engine, "checkin")
    def checkin(*args):
        counts["checkin"] += 1

    @event.listens_for(engine, "before_cursor_execute")
    def before_sql(conn, cursor, statement, parameters, context, many):
        sql_started[id(context)] = perf_counter()
        normalized = statement.strip().upper()

        if normalized.startswith(("SET TRANSACTION", "SET LOCAL")):
            counts["benchmark_control_sql"] += 1
        else:
            counts["application_sql"] += 1

    @event.listens_for(engine, "after_cursor_execute")
    def after_sql(conn, cursor, statement, parameters, context, many):
        sql_elapsed.append(
            (perf_counter() - sql_started.pop(id(context))) * 1000
        )

    try:
        STAGE = "revision verification"

        from sqlalchemy import create_engine

        migrator_url = settings["M0_TEST_DATABASE_URL"]
        verify_connection(migrator_url, "smb_pos_m0_migrator")

        revision_engine = create_engine(
            migrator_url,
            connect_args={
                "sslmode": "require",
                "connect_timeout": 8,
            },
            hide_parameters=True,
        )

        try:
            with revision_engine.connect() as conn:
                conn.exec_driver_sql("SET TRANSACTION READ ONLY")
                conn.exec_driver_sql(
                    "SET LOCAL statement_timeout = '15s'"
                )

                revision = conn.exec_driver_sql(
                    "SELECT version_num FROM public.alembic_version"
                ).scalar_one()

                if revision != "34e5ab9c7d21":
                    raise RuntimeError("Unexpected migration revision")
        finally:
            revision_engine.dispose()

        print("PASS: Guarded migration revision verified")

        STAGE = "private authentication input"

        print("Enter an existing synthetic Tenant A access token.")
        print("The token will not be displayed or saved.")

        token = secure_password("Access token: ").strip()

        if not token:
            raise RuntimeError("Missing access token")

        headers = {"Authorization": "Bearer " + token}

        paths = {
            "supplier_list":
                "/suppliers?include_total=true&limit=25",
            "supplier_search":
                "/suppliers?include_total=true&search=Synthetic&limit=25",
            "supplier_profile":
                f"/suppliers/{SUPPLIER}",
            "category_list":
                "/supplier-categories?include_total=true&limit=25",
        }

        original_client = dependencies.new_auth_client

        with TestClient(app) as api:
            STAGE = "synthetic tenant verification"

            with dependencies.authenticated_read(token) as (actor, db):
                if str(actor.business_id) != TENANT:
                    raise RuntimeError("Unexpected tenant")
                if actor.is_platform_admin:
                    raise RuntimeError("Platform actor prohibited")

            from app.models.supplier_category import SupplierCategory

            with dependencies.authenticated_read(token) as (actor, db):
                if str(actor.business_id) != TENANT:
                    raise RuntimeError("Unexpected category verification tenant")

                allowed_category_ids = {
                    str(row[0])
                    for row in db.query(SupplierCategory.id).filter(
                        SupplierCategory.business_id == actor.business_id
                    ).all()
                }

            print("PASS: Tenant category identities verified")

            with patch.object(
                dependencies, "new_auth_client",
                timings.wrap("auth_client_construct", original_client)
            ), patch.object(
                dependencies, "resolve_actor",
                timings.wrap("actor_resolution", dependencies.resolve_actor)
            ), patch.object(
                dependencies, "is_revoked",
                timings.wrap("revocation_check", dependencies.is_revoked)
            ), patch.object(
                supplier_service, "get_suppliers_in_transaction",
                timings.wrap(
                    "domain_service",
                    supplier_service.get_suppliers_in_transaction
                )
            ), patch.object(
                supplier_service, "get_supplier_profile",
                timings.wrap(
                    "domain_service",
                    supplier_service.get_supplier_profile
                )
            ), patch.object(
                supplier_category_service, "list_categories",
                timings.wrap(
                    "domain_service",
                    supplier_category_service.list_categories
                )
            ):
                from supabase_auth._sync.gotrue_base_api import SyncGoTrueBaseAPI

                original_request = SyncGoTrueBaseAPI._request

                def measured_provider(client, *args, **kwargs):
                    with timings.span("auth_provider"):
                        return original_request(client, *args, **kwargs)

                with patch.object(
                    SyncGoTrueBaseAPI, "_request", measured_provider
                ):
                    for operation, path in paths.items():
                        STAGE = operation

                        for index in range(35):
                            phase = "cold" if index < 5 else "warm"

                            if phase == "cold":
                                engine.dispose()

                            timings.phase = phase
                            timings.operation = operation

                            counts.clear()
                            sql_elapsed.clear()
                            sql_started.clear()

                            with timings.span("api_total"):
                                response = api.get(path, headers=headers)

                            if response.status_code != 200:
                                print("HTTP status:", response.status_code)
                                raise RuntimeError("Request failed")

                            data = response.json()

                            if operation == "supplier_profile":
                                rows = [data]
                                if data["id"] != SUPPLIER:
                                    raise RuntimeError("Unexpected supplier")
                            else:
                                rows = data["items"]

                            if operation == "category_list":
                                if any(
                                    str(row["id"]) not in allowed_category_ids
                                    for row in rows
                                ):
                                    raise RuntimeError("Category tenant mismatch")
                            elif any(
                                str(row.get("business_id")) != TENANT
                                for row in rows
                            ):
                                raise RuntimeError("Supplier tenant mismatch")

                            if counts["checkout"] != counts["checkin"]:
                                raise RuntimeError("Connection leak")

                            if counts["checkout"] > 2:
                                raise RuntimeError("Checkout budget exceeded")

                            prefix = f"{phase}/{operation}"

                            timings.values[
                                prefix + "/sql_total_including_controls"
                            ].append(sum(sql_elapsed))

                            timings.values[
                                prefix + "/application_sql_count"
                            ].append(counts["application_sql"])

                            timings.values[
                                prefix + "/checkouts"
                            ].append(counts["checkout"])

                            print(json.dumps({
                                "operation": operation,
                                "phase": phase,
                                "sample": index + 1,
                                "status": response.status_code,
                                "returned_rows": len(rows),
                                "total_rows": data.get("total"),
                                "search_match": bool(rows)
                                    if operation == "supplier_search"
                                    else None,
                                "counts": dict(counts),
                            }), flush=True)

        timings.report("REV-005 supplier baseline")
        print("PASS: 140 read-only authenticated requests completed")

    except Exception:
        print("PARTIAL BENCHMARK RESULTS", flush=True)
        if timings.values:
            timings.report("REV-005 partial baseline")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        from fastapi import HTTPException

        if isinstance(exc, HTTPException):
            print(f"HTTP status: {exc.status_code}")

            safe_details = {
                "Session revoked",
                "Invalid credentials",
                "Invalid session",
                "Session expired",
                "Session verification unavailable",
                "Authentication service unavailable",
                "Account unavailable",
                "Not authenticated",
            }

            detail = exc.detail
            if isinstance(detail, str) and detail in safe_details:
                print(f"HTTP detail: {detail}")
            else:
                print("HTTP detail: Unclassified")

        raise SystemExit(
            f"BLOCKED: {STAGE} ({type(exc).__name__})"
        ) from None
