"""Isolated PostgreSQL 17 invitation migration, RLS, seat and restore checks."""

import os
import base64
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid4, uuid5

import psycopg
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation import m0_runner_recovery as m0
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1 import m1_2_runner_enforcement as rls
from tests.m1 import m1_3_runner_admin as admin


HEAD = "e05f60718293"


def migrate() -> None:
    if m0.revision("m0_upgrade") != admin.HEAD:
        raise RunnerGuardError("Invitation runner requires exact M1.3 administration revision")
    environment = os.environ.copy()
    environment["M0_RUNNER_DATABASE"] = "m0_upgrade"
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", HEAD],
                            cwd=m0.ROOT, env=environment, capture_output=True, timeout=180)
    if result.returncode or m0.revision("m0_upgrade") != HEAD:
        raise RunnerGuardError("Invitation migration failed")


def runtime_checks(database: str) -> None:
    verify_runner(runner_url(database, "m0_runtime"), database=database, role="m0_runtime")
    with psycopg.connect(runner_url(database, "m0_runtime"), autocommit=True) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SELECT count(*) FROM employee_invitations")
                if cur.fetchone() != (0,):
                    raise RunnerGuardError("Missing context exposed invitations")
                cur.execute("SELECT count(*) FROM businesses WHERE seat_cap IS NOT NULL")
                if cur.fetchone() != (0,):
                    raise RunnerGuardError("Missing context exposed seat capacity")
        business, _, _, profile = BUSINESSES[0]
        sibling, _, _, sibling_profile = BUSINESSES[1]
        owner_role = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business}")
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                cur.execute("SELECT seat_cap FROM businesses WHERE id=%s", (sibling,))
                if cur.fetchone() is not None:
                    raise RunnerGuardError("Cross-tenant seat capacity exposed")
                admin.expect_denied(conn, "INSERT INTO profiles(id,name,business_id,role_id,status,email) VALUES (%s,'Uninvited',%s,%s,'active','uninvited@example.invalid')",
                                    (uuid4(), business, owner_role))
                admin.expect_denied(conn, "INSERT INTO employee_invitations(id,business_id,invited_by,role_id,email,name,status,reserved_until) VALUES (%s,%s,%s,%s,'cross@example.invalid','Cross','dispatching',now()+interval '1 day')",
                                    (uuid4(), sibling, sibling_profile, uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{sibling}")))
                try:
                    admin.expect_denied(conn, "UPDATE businesses SET seat_cap=999 WHERE id=%s", (business,), "P0001")
                except RunnerGuardError:
                    admin.expect_denied(conn, "UPDATE businesses SET seat_cap=999 WHERE id=%s", (business,))
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SELECT nullif(current_setting('app.business_id',true),'')")
                if cur.fetchone() != (None,):
                    raise RunnerGuardError("Invitation tenant context leaked across transactions")
    print(f"PASS {database}: invitation RLS, missing/cross-tenant context, uninvited profile and seat-cap write denial", flush=True)


def service_checks(database: str) -> None:
    os.environ["DATABASE_URL"] = runner_url(database, "m0_runtime")
    os.environ["SUPABASE_URL"] = "https://synthetic.invalid"
    os.environ["SUPABASE_KEY"] = "synthetic-test-only"
    os.environ["SUPABASE_ADMIN_KEY"] = "synthetic-admin-test-only"
    os.environ["INVITE_REDIRECT_URL"] = "http://localhost:3000/accept-invite"
    from app.auth.actor import Actor
    from app.database.tenant_context import tenant_session
    from app.schemas.user import EmployeeInvite, EmployeeInviteActivation
    from app.services import invitation_service

    engine = create_engine(make_url(runner_url(database, "m0_runtime"))
                           .set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "disable"})
    factory = sessionmaker(bind=engine, autoflush=False)
    actor_id = BUSINESSES[0][3]
    business_id = BUSINESSES[0][0]
    owner_role = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business_id}")
    actor = Actor(actor_id, "Synthetic Owner", business_id, owner_role,
                  "active", False, datetime.now(timezone.utc))
    provider_id = uuid4()
    calls = []
    updates = []
    update_entered, update_release = Event(), Event()

    class FakeAuth:
        def __init__(self):
            self.admin = self

        def close(self):
            pass

        def invite_user_by_email(self, email, options):
            calls.append((email, options))
            return SimpleNamespace(user=SimpleNamespace(id=provider_id, email=email))

        def get_user(self, token):
            return SimpleNamespace(user=SimpleNamespace(id=provider_id, email="employee@example.com"))

        def set_session(self, access, refresh):
            return SimpleNamespace(user=SimpleNamespace(id=provider_id))

        def update_user(self, attributes):
            if len(attributes["password"]) < 12:
                raise RunnerGuardError("Weak test password reached provider")
            updates.append(attributes["password"])
            update_entered.set()
            if not update_release.wait(10):
                raise RunnerGuardError("Synthetic provider was not released")
            raise RuntimeError("Synthetic response lost after password update")

        def sign_in_with_password(self, credentials):
            if credentials["password"] != "synthetic-password-123":
                raise RuntimeError("Synthetic password not confirmed")
            return SimpleNamespace(user=SimpleNamespace(id=provider_id,
                                                         email="employee@example.com"))

    def fake_client():
        return SimpleNamespace(auth=FakeAuth())

    payload = EmployeeInvite(first_name="Synthetic", last_name="Employee",
                             email="employee@example.com", role_id=BUSINESSES[0][2])
    try:
        with psycopg.connect(runner_url(database)) as migrator:
            with migrator.cursor() as cur:
                cur.execute("UPDATE businesses SET seat_cap=2 WHERE id=%s", (business_id,))
                cur.execute("UPDATE businesses SET seat_cap=1 WHERE id=%s", (BUSINESSES[1][0],))
            migrator.commit()
        with patch.object(invitation_service, "tenant_session", lambda caller: tenant_session(caller, factory)), \
             patch.object(invitation_service, "SessionLocal", factory), \
             patch.object(invitation_service, "new_admin_auth_client", fake_client), \
             patch.object(invitation_service, "new_auth_client", fake_client), \
             patch.object(invitation_service, "is_revoked", return_value=False):
            with ThreadPoolExecutor(max_workers=2) as workers:
                futures = [workers.submit(invitation_service.invite_employee, payload, actor) for _ in range(2)]
                outcomes = []
                for future in futures:
                    try:
                        outcomes.append(future.result())
                    except HTTPException as exc:
                        outcomes.append(exc.status_code)
            if len([item for item in outcomes if isinstance(item, dict)]) != 1 or outcomes.count(409) != 1:
                raise RunnerGuardError("Concurrent seat reservation did not admit exactly one employee")
            invite = next(item for item in outcomes if isinstance(item, dict))
            if len(calls) != 1 or calls[0][1]["data"]["smb_pos_invitation_id"] != str(invite["id"]):
                raise RunnerGuardError("Invitation provider call was duplicated or unbound")
            if invitation_service.seat_summary(actor)["available"] != 0:
                raise RunnerGuardError("Pending invitation did not reserve the final seat")
            activation = EmployeeInviteActivation(
                invitation_id=invite["id"], access_token="synthetic-access-token-long",
                refresh_token="synthetic-refresh-token-long", password="synthetic-password-123")
            with ThreadPoolExecutor(max_workers=2) as workers:
                first = workers.submit(invitation_service.activate_invitation, activation)
                if not update_entered.wait(10):
                    if first.done():
                        first.result()
                    raise RunnerGuardError("Activation did not reach provider")
                with psycopg.connect(runner_url(database, "m0_runtime"), autocommit=True) as runtime:
                    with runtime.transaction():
                        with runtime.cursor() as cur:
                            cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(actor_id),))
                            cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business_id),))
                            admin.expect_denied(runtime,
                                "INSERT INTO profiles(id,name,business_id,role_id,status,email) VALUES (%s,'Premature',%s,%s,'active',%s)",
                                (provider_id, business_id, BUSINESSES[0][2], "employee@example.com"))
                try:
                    invitation_service.activate_invitation(EmployeeInviteActivation(
                        invitation_id=invite["id"], access_token="synthetic-access-token-long",
                        refresh_token="synthetic-refresh-token-long", password="different-password-123"))
                except HTTPException as exc:
                    if exc.status_code != 409:
                        raise RunnerGuardError("Concurrent activation had wrong denial") from None
                else:
                    raise RunnerGuardError("Concurrent activation reached provider")
                update_release.set()
                try:
                    first.result()
                except HTTPException as exc:
                    if exc.status_code != 503:
                        raise RunnerGuardError("Ambiguous provider outcome had wrong status") from None
                else:
                    raise RunnerGuardError("Ambiguous provider result claimed activation")
            if updates != ["synthetic-password-123"]:
                raise RunnerGuardError("Password provider was called more than once")
            from app.schemas.user import EmployeeInviteCompletion
            invitation_service.complete_activation(EmployeeInviteCompletion(
                invitation_id=invite["id"], email="employee@example.com",
                password="synthetic-password-123"))
            if invitation_service.seat_summary(actor)["active"] != 2 or invitation_service.seat_summary(actor)["pending"] != 0:
                raise RunnerGuardError("Activation did not convert reserved seat to active membership")
        with psycopg.connect(runner_url(database)) as migrator:
            with migrator.cursor() as cur:
                cur.execute("SELECT count(*) FROM profiles WHERE id=%s AND business_id=%s AND status='active'",
                            (provider_id, business_id))
                if cur.fetchone() != (1,):
                    raise RunnerGuardError("Provider identity not activated in approved tenant")
    finally:
        engine.dispose()
        os.environ.pop("DATABASE_URL", None)
    print(f"PASS {database}: concurrent cap, single provider invite, reserved-to-active conversion and tenant membership", flush=True)


def restore_and_check() -> None:
    if m0.revision("m0_restore") is not None:
        raise RunnerGuardError("Invitation restore target is not empty")
    container = os.environ["M0_SERVICE_CONTAINER_ID"]
    m0.run("docker", "exec", container, "pg_dump", "-U", "m0_migrator", "-d", "m0_upgrade",
           "--format=custom", "--no-owner", "--file=/tmp/m1-3-invitations.dump")
    listing = m0.run("docker", "exec", container, "pg_restore", "--list", "/tmp/m1-3-invitations.dump")
    if "TABLE DATA public employee_invitations" not in listing:
        raise RunnerGuardError("Invitation archive missing intent table")
    m0.run("docker", "exec", container, "pg_restore", "-U", "m0_migrator", "-d", "m0_restore",
           "--exit-on-error", "--no-owner", "/tmp/m1-3-invitations.dump")
    if m0.revision("m0_restore") != HEAD:
        raise RunnerGuardError("Invitation restored revision mismatch")
    runtime_checks("m0_restore")


def authenticated_me_checks(database: str) -> None:
    """Exercise the real /me dependency and actor resolution against runtime RLS."""
    from fastapi.testclient import TestClient
    from app.auth import dependencies
    from app.auth.actor import Actor
    from app.auth.session_revocation import register_app_session
    from app.database.tenant_context import tenant_session
    from app.main import app

    engine = create_engine(make_url(runner_url(database, "m0_runtime"))
                           .set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "disable"})
    factory = sessionmaker(bind=engine, autoflush=False)
    business_id, _, _, actor_id = BUSINESSES[0]
    role_id = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business_id}")
    owner = Actor(actor_id, "Synthetic Owner", business_id, role_id,
                  "active", False, datetime.now(timezone.utc))
    session_id = uuid4()
    claims = base64.urlsafe_b64encode(json.dumps({"session_id": str(session_id)}).encode()).decode().rstrip("=")
    token = f"header.{claims}.synthetic"

    class FakeAuth:
        def close(self):
            pass

        def get_user(self, access_token):
            if access_token != token:
                raise RuntimeError("Unexpected synthetic token")
            return SimpleNamespace(user=SimpleNamespace(id=actor_id))

    try:
        with tenant_session(owner, factory) as db:
            register_app_session(db, token, owner)
        with patch.object(dependencies, "SessionLocal", factory), \
             patch.object(dependencies, "is_revoked", return_value=False), \
             patch.object(dependencies, "new_auth_client", lambda: SimpleNamespace(auth=FakeAuth())):
            with TestClient(app) as client:
                response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
        if response.status_code != 200:
            raise RunnerGuardError(f"Authenticated /me returned {response.status_code}")
        body = response.json()
        if (body["id"] != str(actor_id) or body["business_id"] != str(business_id) or
                body["role_id"] != str(role_id) or
                not {"email", "phone", "designation"} <= body.keys()):
            raise RunnerGuardError("Authenticated /me did not serialize resolved Actor")
    finally:
        engine.dispose()
    print(f"PASS {database}: authenticated /me resolved Actor and serialized profile contact fields", flush=True)


def main() -> None:
    populated = os.getenv("M1_3_POPULATED") == "1"
    rls.build_schema(populated)
    rls.seed(populated, canonical_invoice_numbers=True)
    admin.migrate()
    admin.seed_owners("m0_upgrade")
    migrate()
    admin.runtime_checks("m0_upgrade")
    runtime_checks("m0_upgrade")
    if populated:
        restore_and_check()

    from tests.m1.rev003_runner_migration import HEAD as CURRENT_HEAD

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", CURRENT_HEAD],
        cwd=m0.ROOT,
        env={**os.environ, "M0_RUNNER_DATABASE": "m0_upgrade"},
        check=True,
        timeout=300,
    )

    if m0.revision("m0_upgrade") != CURRENT_HEAD:
        raise RunnerGuardError("Current invitation service schema mismatch")

    service_checks("m0_upgrade")
    authenticated_me_checks("m0_upgrade")
    admin.service_checks("m0_upgrade")
    os.environ.pop("DATABASE_URL", None)
    print(f"PASS M1.3 invitations: {'populated upgrade and restore' if populated else 'fresh installation'}", flush=True)


if __name__ == "__main__":
    main()
