"""Disposable PostgreSQL 17 M1.3 fresh/upgrade, runtime and restore acceptance."""

import os
import base64
import json
import subprocess
import sys
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid4, uuid5

import psycopg
from sqlalchemy import create_engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import sessionmaker

from app.database.m0_runner_guard import RunnerGuardError, runner_url, verify_runner
from tests.foundation import m0_runner_recovery as m0
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1 import m1_2_runner_enforcement as rls


HEAD = "d94e5f607182"
PERMISSIONS = ("users.read", "roles.read", "roles.manage", "users.assign_role", "users.deactivate")


def migrate() -> None:
    if m0.revision("m0_upgrade") != rls.HEAD:
        raise RunnerGuardError("M1.3 runner requires exact M1.2 revision")
    env = os.environ.copy()
    env["M0_RUNNER_DATABASE"] = "m0_upgrade"
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", HEAD],
                            cwd=m0.ROOT, env=env, capture_output=True, timeout=180)
    if result.returncode or m0.revision("m0_upgrade") != HEAD:
        raise RunnerGuardError("M1.3 migration failed; inspect guarded CI logs")


def seed_owners(database: str) -> None:
    with psycopg.connect(runner_url(database)) as conn:
        with conn.cursor() as cur:
            for business, _, old_role, profile in BUSINESSES:
                cur.execute("SELECT business_id,role_id,status,is_platform_admin FROM profiles WHERE id=%s", (profile,))
                if cur.fetchone() != (business, old_role, "active", False):
                    raise RunnerGuardError("M1.3 owner fixture mapping changed")
                owner_role = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business}")
                cur.execute("INSERT INTO roles(id,name,business_id,is_owner) VALUES (%s,'Owner',%s,true)",
                            (owner_role, business))
                cur.execute("UPDATE profiles SET role_id=%s WHERE id=%s", (owner_role, profile))
                for name in PERMISSIONS:
                    cur.execute("""INSERT INTO role_permissions(business_id,role_id,permission_id)
                        SELECT %s,%s,id FROM permissions WHERE name=%s""", (business, owner_role, name))
        conn.commit()


def expect_denied(conn, statement: str, params: tuple, code: str = "42501") -> None:
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(statement, params)
    except psycopg.Error as exc:
        if exc.sqlstate == code:
            return
        raise RunnerGuardError(f"M1.3 wrong denial SQLSTATE: {exc.sqlstate}") from None
    raise RunnerGuardError("M1.3 expected denial did not occur")


def runtime_checks(database: str) -> None:
    verify_runner(runner_url(database, "m0_runtime"), database=database, role="m0_runtime")
    with psycopg.connect(runner_url(database, "m0_runtime"), autocommit=True) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SELECT count(*) FROM public.app_sessions")
                if cur.fetchone() != (0,):
                    raise RunnerGuardError("Missing context exposed app_sessions")
                expect_denied(conn, "SELECT count(*) FROM public.admin_audit_events", ())
                expect_denied(conn, "INSERT INTO app_sessions(session_id,business_id,profile_id,epoch) VALUES (%s,%s,%s,1)",
                              (uuid4(), BUSINESSES[0][0], BUSINESSES[0][3]))
                expect_denied(conn, "INSERT INTO admin_audit_events(id,business_id,actor_id,action,target_id,details) VALUES (%s,%s,%s,'missing',%s,'{}')",
                              (uuid4(), BUSINESSES[0][0], BUSINESSES[0][3], BUSINESSES[0][3]))
        for business, _, _, profile in BUSINESSES:
            with psycopg.connect(runner_url(database)) as migrator:
                with migrator.cursor() as cur:
                    cur.execute("SELECT role_id FROM profiles WHERE id=%s", (profile,))
                    owner_role = cur.fetchone()[0]
            sibling_business, _, _, sibling_profile = next(row for row in BUSINESSES if row[0] != business)
            sibling_owner = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{sibling_business}")
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.actor_id',%s,true)", (str(profile),))
                    cur.execute("SELECT set_config('app.business_id',%s,true)", (str(business),))
                    cur.execute("SELECT is_owner FROM roles WHERE id=%s", (owner_role,))
                    if cur.fetchone() != (True,):
                        raise RunnerGuardError("Owner role not visible to own tenant")
                    expect_denied(conn, "INSERT INTO roles(id,business_id,name,is_owner) VALUES (%s,%s,'Escalation',true)",
                                  (uuid4(), business))
                    expect_denied(conn, "UPDATE roles SET is_owner=false WHERE id=%s", (owner_role,))
                    expect_denied(conn, "UPDATE profiles SET status='inactive' WHERE id=%s", (profile,), "P0001")
                    expect_denied(conn, "UPDATE profiles SET session_epoch=0 WHERE id=%s", (profile,), "P0001")
                    expect_denied(conn, "INSERT INTO roles(id,business_id,name) VALUES (%s,%s,'Wrong tenant')",
                                  (uuid4(), sibling_business))
                    expect_denied(conn, "INSERT INTO app_sessions(session_id,business_id,profile_id,epoch) VALUES (%s,%s,%s,1)",
                                  (uuid4(), sibling_business, sibling_profile))
                    expect_denied(conn, "INSERT INTO admin_audit_events(id,business_id,actor_id,action,target_id,details) VALUES (%s,%s,%s,'wrong',%s,'{}')",
                                  (uuid4(), sibling_business, sibling_profile, sibling_profile))
                    cur.execute("SELECT id FROM permissions WHERE name='users.read'")
                    permission_id = cur.fetchone()[0]
                    expect_denied(conn, "INSERT INTO role_permissions(business_id,role_id,permission_id) VALUES (%s,%s,%s)",
                                  (business, owner_role, permission_id), "P0001")
                    expect_denied(conn, "DELETE FROM role_permissions WHERE business_id=%s AND role_id=%s AND permission_id=%s",
                                  (business, owner_role, permission_id), "P0001")
                    expect_denied(conn, "INSERT INTO role_permissions(business_id,role_id,permission_id) VALUES (%s,%s,%s)",
                                  (sibling_business, sibling_owner, permission_id))
                    cur.execute("UPDATE roles SET name='Wrong tenant' WHERE id=%s", (sibling_owner,))
                    if cur.rowcount:
                        raise RunnerGuardError("Cross-tenant role update succeeded")
                    cur.execute("UPDATE profiles SET status='inactive' WHERE id=%s", (sibling_profile,))
                    if cur.rowcount:
                        raise RunnerGuardError("Cross-tenant profile update succeeded")
                    cur.execute("SELECT count(*) FROM roles WHERE business_id=%s", (sibling_business,))
                    if cur.fetchone() != (0,):
                        raise RunnerGuardError("Cross-tenant role exposed")
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SELECT nullif(current_setting('app.business_id',true),'')")
                    if cur.fetchone() != (None,):
                        raise RunnerGuardError("Tenant context survived commit")
    print(f"PASS {database}: non-owner Owner/grant protection, last-owner and epoch denials, cross-tenant reads/writes, context clearing", flush=True)


def service_checks(database: str) -> None:
    # The normal service code uses this isolated runtime engine through an
    # actor-bound session factory. No external Auth call is made in this probe.
    os.environ["DATABASE_URL"] = runner_url(database, "m0_runtime")
    os.environ.setdefault("SUPABASE_URL", "https://synthetic.invalid")
    os.environ.setdefault("SUPABASE_KEY", "synthetic-test-only")
    from app.auth.actor import Actor
    from app.auth.session_revocation import register_app_session, require_active_app_session
    from app.database.tenant_context import tenant_session
    from app.services import role_service, user_service
    from app.schemas.role import RoleCreate, RoleUpdate
    from fastapi import HTTPException

    engine = create_engine("postgresql+psycopg://m0_runtime@127.0.0.1:55432/" + database,
                           connect_args={"sslmode": "disable"}, pool_size=2, max_overflow=0)
    factory = sessionmaker(bind=engine, autoflush=False)
    open_session = lambda actor: tenant_session(actor, factory)
    business, _, _, profile = BUSINESSES[0]
    owner_role = uuid5(NAMESPACE_URL, f"m1-3-ci-owner-{business}")
    owner = Actor(profile, "Synthetic owner", business, owner_role, "active", False,
                  datetime.now(timezone.utc))
    try:
        with patch.object(role_service, "tenant_session", open_session), \
             patch.object(user_service, "tenant_session", open_session):
            started = perf_counter()
            managed = role_service.create_role(RoleCreate(name="Synthetic admin",
                permission_names=list(PERMISSIONS)), owner)
            create_ms = (perf_counter() - started) * 1000
            managed_id = managed["id"]
            employee_id = uuid5(NAMESPACE_URL, "m1-3-ci-employee")
            with psycopg.connect(runner_url(database)) as migrator:
                with migrator.cursor() as cur:
                    cur.execute("INSERT INTO profiles(id,name,business_id,role_id,status) VALUES (%s,'Synthetic employee',%s,%s,'active')",
                                (employee_id, business, managed_id))
                migrator.commit()
            employee = Actor(employee_id, "Synthetic employee", business, managed_id,
                             "active", False, datetime.now(timezone.utc))
            limited_id = role_service.create_role(RoleCreate(name="Limited administrator",
                permission_names=["users.read", "roles.read", "roles.manage", "users.assign_role"]), owner)["id"]
            empty_id = role_service.create_role(RoleCreate(name="No administration",
                permission_names=[]), owner)["id"]
            limited_profile_id = uuid5(NAMESPACE_URL, "m1-3-ci-limited-actor")
            target_id = uuid5(NAMESPACE_URL, "m1-3-ci-limited-target")
            with psycopg.connect(runner_url(database)) as migrator:
                with migrator.cursor() as cur:
                    cur.execute("INSERT INTO profiles(id,name,business_id,role_id,status) VALUES (%s,'Limited actor',%s,%s,'active')",
                                (limited_profile_id, business, limited_id))
                    cur.execute("INSERT INTO profiles(id,name,business_id,role_id,status) VALUES (%s,'Limited target',%s,%s,'active')",
                                (target_id, business, empty_id))
                migrator.commit()
            limited = Actor(limited_profile_id, "Limited actor", business, limited_id,
                            "active", False, datetime.now(timezone.utc))
            def token(session_id):
                claims = base64.urlsafe_b64encode(json.dumps({"session_id": str(session_id)}).encode()).decode().rstrip("=")
                return f"header.{claims}.synthetic"
            first_token = token(uuid4())
            with open_session(employee) as db:
                register_app_session(db, first_token, employee)
                require_active_app_session(db, first_token, employee)
            for action in (
                lambda: role_service.update_role(managed_id, RoleUpdate(name="Escalated",
                    permission_names=list(PERMISSIONS), expected_name="Synthetic admin",
                    expected_permission_names=list(PERMISSIONS)), employee),
                lambda: user_service.assign_role(employee_id, owner_role, employee),
                lambda: user_service.deactivate_user(profile, employee),
                lambda: role_service.create_role(RoleCreate(name="Forbidden grant",
                    permission_names=["users.deactivate"]), limited),
                lambda: role_service.update_role(managed_id, RoleUpdate(name="Forbidden edit",
                    permission_names=["roles.read"], expected_name="Synthetic admin",
                    expected_permission_names=list(PERMISSIONS)), limited),
                lambda: user_service.assign_role(target_id, managed_id, limited),
                lambda: role_service.update_role(owner_role, RoleUpdate(name="Changed",
                    permission_names=list(PERMISSIONS), expected_name="Owner",
                    expected_permission_names=list(PERMISSIONS)), owner),
                lambda: user_service.deactivate_user(profile, owner),
            ):
                try:
                    action()
                except HTTPException as exc:
                    if exc.status_code != 403:
                        raise RunnerGuardError(f"Wrong service denial status: {exc.status_code}") from None
                except DBAPIError as exc:
                    if getattr(exc.orig, "sqlstate", None) != "P0001":
                        raise RunnerGuardError("Wrong database denial for protected service mutation") from None
                else:
                    raise RunnerGuardError("Protected M1.3 service mutation succeeded")
            started = perf_counter()
            role_service.update_role(managed_id, RoleUpdate(name="Synthetic admin",
                permission_names=["users.read", "roles.read"], expected_name="Synthetic admin",
                expected_permission_names=list(PERMISSIONS)), owner)
            update_ms = (perf_counter() - started) * 1000
            try:
                role_service.update_role(managed_id, RoleUpdate(name="Stale overwrite",
                    permission_names=["users.read"], expected_name="Synthetic admin",
                    expected_permission_names=list(PERMISSIONS)), owner)
            except HTTPException as exc:
                if exc.status_code != 409:
                    raise RunnerGuardError("Stale role edit had wrong denial status") from None
            else:
                raise RunnerGuardError("Stale role edit was accepted")
            with open_session(employee) as db:
                try:
                    require_active_app_session(db, first_token, employee)
                except HTTPException as exc:
                    if exc.status_code != 401:
                        raise
                else:
                    raise RunnerGuardError("Old session survived role permission change")
            second_token = token(uuid4())
            with open_session(employee) as db:
                register_app_session(db, second_token, employee)
            started = perf_counter()
            user_service.deactivate_user(employee_id, owner)
            deactivate_ms = (perf_counter() - started) * 1000
            with open_session(employee) as db:
                try:
                    require_active_app_session(db, second_token, employee)
                except HTTPException as exc:
                    if exc.status_code != 401:
                        raise
                else:
                    raise RunnerGuardError("Employee session survived deactivation")
            second_owner_id = uuid5(NAMESPACE_URL, "m1-3-ci-second-owner")
            with psycopg.connect(runner_url(database)) as migrator:
                with migrator.cursor() as cur:
                    cur.execute("INSERT INTO profiles(id,name,business_id,role_id,status) VALUES (%s,'Second synthetic owner',%s,%s,'active')",
                                (second_owner_id, business, owner_role))
                migrator.commit()
            second_owner = Actor(second_owner_id, "Second synthetic owner", business,
                                 owner_role, "active", False, datetime.now(timezone.utc))
            def remove_self(account):
                try:
                    user_service.deactivate_user(account.id, account)
                    return "committed"
                except DBAPIError as exc:
                    if getattr(exc.orig, "sqlstate", None) == "P0001":
                        return "last-owner-denied"
                    raise
                except HTTPException as exc:
                    if exc.status_code == 403:
                        return "last-owner-denied"
                    raise
            with ThreadPoolExecutor(max_workers=2) as workers:
                outcomes = list(workers.map(remove_self, (owner, second_owner)))
            if sorted(outcomes) != ["committed", "last-owner-denied"]:
                raise RunnerGuardError(f"Concurrent last-owner outcomes invalid: {outcomes}")
            with psycopg.connect(runner_url(database)) as migrator:
                with migrator.cursor() as cur:
                    cur.execute("""SELECT count(*) FROM profiles p JOIN roles r ON r.id=p.role_id
                        WHERE p.business_id=%s AND p.status='active' AND r.is_owner""", (business,))
                    if cur.fetchone() != (1,):
                        raise RunnerGuardError("Concurrent deactivation removed final owner")
    finally:
        engine.dispose()
    print(f"PASS {database}: service grant ceiling, actor-held/Owner denial, authorized deactivation, session invalidation and concurrent last-owner protection", flush=True)
    print(f"TIMING {database} in-process ms: role_create={create_ms:.1f} role_update={update_ms:.1f} deactivate={deactivate_ms:.1f}", flush=True)


def restore_and_check() -> None:
    container = os.environ["M0_SERVICE_CONTAINER_ID"]
    if m0.revision("m0_restore") is not None:
        raise RunnerGuardError("M1.3 restore target is not empty")
    m0.run("docker", "exec", container, "pg_dump", "-U", "m0_migrator", "-d", "m0_upgrade",
           "--format=custom", "--no-owner", "--file=/tmp/m1-3-admin.dump")
    listing = m0.run("docker", "exec", container, "pg_restore", "--list", "/tmp/m1-3-admin.dump")
    if "TABLE DATA public app_sessions" not in listing:
        raise RunnerGuardError("M1.3 archive missing session table")
    m0.run("docker", "exec", container, "pg_restore", "-U", "m0_migrator", "-d", "m0_restore",
           "--exit-on-error", "--no-owner", "/tmp/m1-3-admin.dump")
    if m0.revision("m0_restore") != HEAD:
        raise RunnerGuardError("M1.3 restored revision mismatch")
    runtime_checks("m0_restore")


def main() -> None:
    populated = os.getenv("M1_3_POPULATED") == "1"
    rls.build_schema(populated)
    rls.seed(populated)
    migrate()
    seed_owners("m0_upgrade")
    runtime_checks("m0_upgrade")
    if populated:
        restore_and_check()
    service_checks("m0_upgrade")
    print(f"PASS M1.3 administration: {'populated upgrade and restore' if populated else 'fresh install'}", flush=True)


if __name__ == "__main__":
    main()
