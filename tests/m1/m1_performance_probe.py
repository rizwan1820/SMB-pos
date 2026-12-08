"""Bounded, credential-safe SMB-POS-TEST timing probe; no production fallback.

Default: private-terminal Auth/API timings. --database-only needs no Auth secret.
API timings use in-process ASGI, NOT browser/network/navigation measurements.
"""

import argparse
import base64
from collections import defaultdict
from contextlib import ExitStack, contextmanager
import getpass
import json
import math
import os
import statistics
from time import perf_counter
from unittest.mock import patch
from uuid import UUID

from sqlalchemy import event, select

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection

PROBE_STAGE = "arguments"


class Timings:
    def __init__(self):
        self.values = defaultdict(list)
        self.phase = "cold"
        self.operation = "setup"

    @contextmanager
    def span(self, name):
        started = perf_counter()
        try:
            yield
        finally:
            self.values[f"{self.phase}/{self.operation}/{name}"].append((perf_counter() - started) * 1000)

    def wrap(self, name, function):
        def measured(*args, **kwargs):
            with self.span(name):
                return function(*args, **kwargs)
        return measured

    def report(self, label):
        print(json.dumps({"label": label, "units": "ms", "note": "Nested spans overlap; do not add. Warm p95 is nearest-rank with a small sample."}))
        for name, values in sorted(self.values.items()):
            ordered = sorted(values)
            print(json.dumps({"span": name, "n": len(values), "median": round(statistics.median(values), 2),
                              "p95": round(ordered[math.ceil(.95 * len(values)) - 1], 2),
                              "min": round(min(values), 2), "max": round(max(values), 2)}))


def main():
    global PROBE_STAGE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True, choices=("before", "after"))
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--database-only", action="store_true")
    parser.add_argument("--login-me-count", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    if not 10 <= args.samples <= 30:
        raise RuntimeError("Use 10 to 30 warm samples")
    PROBE_STAGE = "test-project guard"
    settings = load_test_settings()
    runtime_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    identity = verify_connection(runtime_url, "smb_pos_m0_runtime")
    # Pin every application setting before any app/auth imports. dotenv cannot override these.
    os.environ.update(DATABASE_URL=runtime_url, SUPABASE_URL=PROJECT_URL,
                      SUPABASE_KEY="synthetic-construction-only", ENVIRONMENT="development")
    credentials = None
    if not args.database_only:
        PROBE_STAGE = "private credential input"
        key = getpass.getpass("SMB-POS-TEST publishable/anon key (hidden): ").strip()
        email = getpass.getpass("Approved synthetic Auth email (hidden): ").strip()
        password = getpass.getpass("Synthetic Auth password (hidden): ")
        if not all((key, email, password)):
            raise RuntimeError("Private test credentials are required")
        os.environ["SUPABASE_KEY"] = key
        credentials = {"email": email, "password": password}

    PROBE_STAGE = "guarded application imports"
    from app.auth import supabase_auth
    from app.auth.actor import resolve_actor
    from app.auth.session_revocation import require_active_app_session
    from app.database.connection import engine, SessionLocal
    from app.database.tenant_context import bind_verified_actor
    from app.models.app_session import AppSession
    from app.models.profile import Profile
    from tests.m1.link_test_profiles import ACCOUNTS
    from supabase_auth._sync.gotrue_base_api import SyncGoTrueBaseAPI

    timings = Timings()
    sql_started = {}
    explain_candidates = []

    def before_sql(conn, cursor, statement, parameters, context, many):
        sql_started[id(context)] = perf_counter()
        if args.database_only and timings.phase == "cold" and timings.operation == "actor" and statement.lstrip().upper().startswith("SELECT"):
            explain_candidates.append((statement, parameters))

    def after_sql(conn, cursor, statement, parameters, context, many):
        elapsed = (perf_counter() - sql_started.pop(id(context))) * 1000
        timings.values[f"{timings.phase}/{timings.operation}/sql_roundtrip"].append(elapsed)

    event.listen(engine, "before_cursor_execute", before_sql)
    event.listen(engine, "after_cursor_execute", after_sql)
    original_request = SyncGoTrueBaseAPI._request

    def provider_request(client, method, path, *a, **kw):
        # Never output URLs, queries, headers, request data or provider errors.
        stage = {"token": "provider_token", "user": "provider_user", "logout": "provider_logout"}.get(path, "provider_other")
        with timings.span(stage):
            return original_request(client, method, path, *a, **kw)

    with ExitStack() as stack:
        for target, name, stage in ((engine.pool, "connect", "pool_acquire_including_ping"),
                                    (engine.dialect, "connect", "physical_connect"),
                                    (engine.dialect, "do_ping", "pool_ping"),
                                    (engine.dialect, "do_rollback", "rollback"),
                                    (engine.dialect, "do_commit", "commit"),
                                    (supabase_auth, "new_auth_client", "auth_client_construct")):
            stack.enter_context(patch.object(target, name, timings.wrap(stage, getattr(target, name))))
        stack.enter_context(patch.object(SyncGoTrueBaseAPI, "_request", provider_request))
        if args.database_only:
            PROBE_STAGE = "read-only actor samples"
            for index in range(args.samples + 1):
                timings.phase = "cold" if index == 0 else "warm"
                timings.operation = "actor"
                with timings.span("total"):
                    with SessionLocal() as db:
                        bind_verified_actor(db, ACCOUNTS[0][0])
                        actor = resolve_actor(db, ACCOUNTS[0][0])
                        if (actor.id, actor.business_id) != (ACCOUNTS[0][0], ACCOUNTS[0][2]) or actor.role_id is None:
                            raise RuntimeError("Unexpected synthetic actor")
                timings.operation = "construction_only_no_auth_network"
                client = supabase_auth.new_auth_client()
                client.auth.close()
            # Compare the former two-query actor/session path with the combined
            # query using an existing synthetic app session. No Auth call or write.
            with SessionLocal() as db:
                bind_verified_actor(db, ACCOUNTS[0][0])
                actor = resolve_actor(db, ACCOUNTS[0][0])
                session_id = db.execute(select(AppSession.session_id)
                    .join(Profile, (Profile.id == AppSession.profile_id) &
                          (Profile.business_id == AppSession.business_id))
                    .where(AppSession.profile_id == actor.id,
                           AppSession.epoch == Profile.session_epoch).limit(1)).scalar_one_or_none()
            if session_id is not None:
                payload = base64.urlsafe_b64encode(json.dumps({"session_id": str(session_id)}).encode()).decode().rstrip("=")
                synthetic_token = f"header.{payload}.diagnostic"
                for index in range(args.samples):
                    for operation in (("auth_db_before", "auth_db_after") if index % 2 == 0 else
                                      ("auth_db_after", "auth_db_before")):
                        timings.phase, timings.operation = "warm", operation
                        with timings.span("total"):
                            with SessionLocal() as db:
                                bind_verified_actor(db, actor.id)
                                if operation == "auth_db_before":
                                    resolved = resolve_actor(db, actor.id)
                                    require_active_app_session(db, synthetic_token, resolved)
                                else:
                                    resolved = resolve_actor(db, actor.id, session_id=session_id)
                                if resolved.id != actor.id:
                                    raise RuntimeError("Unexpected session actor")
            else:
                print("NOT RUN: no current synthetic app session for DB-path comparison")
            PROBE_STAGE = "read-only query execution plans"
            timings.phase, timings.operation = "diagnostic", "query_plans"
            with engine.connect() as conn:
                conn.exec_driver_sql("SET TRANSACTION READ ONLY")
                for number, (statement, parameters) in enumerate(explain_candidates, 1):
                    plan = conn.exec_driver_sql("EXPLAIN (ANALYZE, FORMAT JSON) " + statement, parameters).scalar_one()[0]
                    # Never print plans, statements, bound parameters or result rows.
                    print(json.dumps({"query_number": number, "server_planning_ms": plan["Planning Time"],
                                      "server_execution_ms": plan["Execution Time"]}))
                conn.rollback()
        else:
            # Validation is outside measured samples. No administrative writes or user creation.
            PROBE_STAGE = "synthetic Auth credential validation"
            print("Guard passed. Validating synthetic Auth identity...", flush=True)
            validation = supabase_auth.new_auth_client()
            verified = validation.auth.sign_in_with_password(credentials)
            if UUID(str(verified.user.id)) not in {account[0] for account in ACCOUNTS}:
                raise RuntimeError("Not an approved synthetic Auth identity")
            PROBE_STAGE = "validation session cleanup"
            validation.auth.admin.sign_out(verified.session.access_token, "local")
            validation.auth.close()
            PROBE_STAGE = "API imports"
            from fastapi.testclient import TestClient
            from app.main import app
            from app.auth.dependencies import get_authenticated_actor
            from fastapi import HTTPException
            timings.values.clear()
            with TestClient(app) as api:
                for index in range(args.samples + 1):
                    timings.phase = "cold" if index == 0 else "warm"
                    timings.operation = "login"
                    PROBE_STAGE = "sample login"
                    with timings.span("api_total"):
                        result = api.post("/login", json=credentials)
                    if result.status_code != 200:
                        raise RuntimeError("Login failed")
                    retained = api.cookies.get("access_token")
                    for number in range(args.login_me_count):
                        PROBE_STAGE = "sample login verification"
                        timings.operation = f"login_me_{number + 1}"
                        with timings.span("api_total"):
                            result = api.get("/me")
                        if result.status_code != 200:
                            raise RuntimeError("Session verification failed")
                    timings.operation = "dashboard"
                    PROBE_STAGE = "sample dashboard"
                    with timings.span("api_total"):
                        result = api.get("/reports/dashboard", params={"range": "today"})
                    if result.status_code != 200:
                        raise RuntimeError("Dashboard failed")
                    timings.operation = "revalidation"
                    PROBE_STAGE = "sample revalidation"
                    with timings.span("api_total"):
                        result = api.get("/me")
                    if result.status_code != 200:
                        raise RuntimeError("Revalidation failed")
                    timings.operation = "logout"
                    PROBE_STAGE = "sample logout"
                    with timings.span("api_total"):
                        result = api.post("/logout")
                    if result.status_code != 200 or api.cookies.get("access_token"):
                        raise RuntimeError("Logout failed")
                    timings.operation = "retained_access_denial"
                    PROBE_STAGE = "sample retained-access denial"
                    try:
                        get_authenticated_actor(retained)
                    except HTTPException as exc:
                        if exc.status_code != 401:
                            raise RuntimeError("Unexpected access denial") from None
                    else:
                        raise RuntimeError("Retained token accepted")
                    print(f"Completed {timings.phase} sample {index} of {args.samples} warm samples", flush=True)
            print("PASS: all sampled logouts denied retained access; refresh/sibling replay uses the separate m1_live_auth_replay check")
        timings.report(args.label)
    engine.dispose()
    print(f"PASS: {identity['role']} on guarded SMB-POS-TEST; in-process API timings exclude browser and browser-to-API network")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Class and fixed stage only; exception strings may contain credentials/URLs.
        raise SystemExit(f"BLOCKED: {PROBE_STAGE} ({type(exc).__name__}); credentials and exception details suppressed") from None
