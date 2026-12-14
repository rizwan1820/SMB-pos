"""Owner-run ONLY: dashboard rehearsal on the restored local recovery database.

No dotenv, production URL, database creation/drop, restore or benchmark fallback.
Fresh/conflict cases roll back; populated success leaves only recovery at HEAD.
"""
import argparse
from contextlib import contextmanager
from getpass import getpass
from pathlib import Path
import os
from uuid import uuid4

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
import sqlalchemy as sa
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import DBAPIError

from app.database.local_benchmark_guard import HOST, PORT, MIGRATOR, RUNTIME
from migrations.versions import f38293a4b5c6_dashboard_permission as migration

DATABASE = "smb_pos_local_recovery"
BASE = migration.down_revision
HEAD = migration.revision
SAVED_SCHEMA = "dashboard_rehearsal_saved"
ROOT = Path(__file__).resolve().parents[2]


class RehearsalError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise RehearsalError(message)


def check_target(raw, role, confirmation):
    require(confirmation == DATABASE, "Explicit recovery database confirmation required")
    require(not any(os.getenv(k) == "1" for k in
                    ("LOCAL_BENCHMARK_MODE", "M0_TEST_MODE", "M0_RUNNER_TEST_MODE")),
            "Unset other database modes before recovery rehearsal")
    try:
        url = make_url(raw)
    except Exception:
        raise RehearsalError("Invalid recovery URL") from None
    require(role in (MIGRATOR, RUNTIME) and url.drivername == "postgresql+psycopg"
            and url.host == HOST and url.port == PORT and url.database == DATABASE
            and url.username == role and bool(url.password) and not url.query,
            "Unexpected recovery destination or role")
    return url


def verify_identity(conn, role):
    row = conn.execute(sa.text("""SELECT current_database(),current_user,
        host(inet_server_addr()),inet_server_port(),current_setting('server_version_num')::int,
        rolsuper,rolbypassrls,rolcreatedb,rolcreaterole,rolreplication
        FROM pg_roles WHERE rolname=current_user""")).one()
    require(tuple(row[:4]) == (DATABASE, role, HOST, PORT) and row[4] // 10000 == 17
            and not any(row[5:]), "Recovery identity/version/privilege mismatch")
    owner = conn.execute(sa.text("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()")).scalar_one()
    require(owner == MIGRATOR, "Recovery database must belong to the migrator")
    rows = conn.execute(sa.text("""SELECT relname,pg_get_userbyid(relowner),relrowsecurity
        FROM pg_class WHERE relnamespace='public'::regnamespace
        AND relname IN ('roles','role_permissions','profiles','permissions')""")).all()
    require(len(rows) == 4 and all(r[1] == MIGRATOR and r[2] for r in rows),
            "Protected table ownership/RLS mismatch")
    if role == RUNTIME:
        elevated = conn.execute(sa.text("""SELECT
            has_database_privilege(current_user,current_database(),'CREATE'),
            has_schema_privilege(current_user,'public','CREATE'),
            pg_has_role(current_user,:migrator,'MEMBER')"""), {"migrator": MIGRATOR}).one()
        require(not any(elevated), "Runtime has elevated recovery privileges")


def revision(conn):
    return conn.execute(sa.text("SELECT version_num FROM public.alembic_version")).scalar_one()


def fingerprint(conn):
    """Hash owner-readable tables; never disable FORCE RLS to inspect ledgers.

    Forced tables are checked structurally by schema_signature; dashboard SQL
    never touches their rows. Their restore equality is separate owner evidence.
    """
    conn.execute(sa.text("SET LOCAL row_security=off"))
    tables = conn.execute(sa.text("""SELECT relname FROM pg_class
        WHERE relnamespace='public'::regnamespace AND relkind='r'
        AND NOT relforcerowsecurity ORDER BY relname""")).scalars().all()
    result = {}
    for table in tables:
        quoted = conn.dialect.identifier_preparer.quote(table)
        result[table] = tuple(conn.execute(sa.text(f"""SELECT count(*),
            md5(coalesce(string_agg(digest,'' ORDER BY digest),''))
            FROM (SELECT md5(row_to_json(t)::text) AS digest FROM public.{quoted} t) s""")).one())
    return result


def schema_signature(conn):
    return conn.execute(sa.text("""SELECT c.relname,pg_get_userbyid(c.relowner),
        c.relacl::text,c.relrowsecurity,c.relforcerowsecurity,
        (SELECT coalesce(jsonb_agg(to_jsonb(p) ORDER BY p.policyname),'[]'::jsonb)::text
         FROM pg_policies p WHERE p.schemaname='public' AND p.tablename=c.relname)
        FROM pg_class c WHERE c.relnamespace='public'::regnamespace AND c.relkind='r'
        ORDER BY c.relname""")).all()


@contextmanager
def rolled_back(conn):
    transaction = conn.begin()
    try:
        conn.execute(sa.text("SET LOCAL lock_timeout='3s'"))
        conn.execute(sa.text("SET LOCAL statement_timeout='120s'"))
        yield
    finally:
        transaction.rollback()


def apply_revision(conn, module, fail_after=None):
    """Execute real Alembic upgrade operations in our guarded caller transaction.

    Does not load migrations/env.py or broaden its benchmark destination guard.
    Version update is in the same transaction, as with ordinary Alembic upgrade.
    """
    context = MigrationContext.configure(conn)
    with Operations.context(context):
        module.upgrade()
    if fail_after == "operations":
        raise RehearsalError("Injected post-write failure")
    conn.execute(sa.text("DELETE FROM public.alembic_version"))
    conn.execute(sa.text("INSERT INTO public.alembic_version(version_num) VALUES (:revision)"),
                 {"revision": module.revision})
    if fail_after == "version":
        raise RehearsalError("Injected version-write failure")


def check_grants(conn):
    permission = conn.execute(sa.text("SELECT id FROM public.permissions WHERE name='report.dashboard'")).scalars().all()
    require(len(permission) == 1, "Expected exactly one dashboard permission")
    expected = set(conn.execute(sa.text("SELECT business_id,id FROM public.roles WHERE is_owner")).all())
    actual = set(conn.execute(sa.text("SELECT business_id,role_id FROM public.role_permissions WHERE permission_id=:id"),
                              {"id": permission[0]}).all())
    require(actual == expected, "Initial dashboard grants must equal protected Owner roles")


def fresh_case(conn):
    # Transactional schema rename preserves every restored row, ACL and policy.
    # Rollback restores public even after a failed migration; no DROP/TRUNCATE.
    with rolled_back(conn):
        require(conn.execute(sa.text("SELECT to_regnamespace(:name)"), {"name": SAVED_SCHEMA}).scalar() is None,
                "Recovery scratch schema already exists")
        conn.execute(sa.text(f"ALTER SCHEMA public RENAME TO {SAVED_SCHEMA}"))
        conn.execute(sa.text("CREATE SCHEMA public"))
        conn.execute(sa.text("SET LOCAL search_path=public"))
        conn.execute(sa.text("CREATE TABLE public.alembic_version(version_num varchar(32) PRIMARY KEY)"))
        config = Config(str(ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(ROOT / "migrations"))
        scripts = ScriptDirectory.from_config(config)
        require(scripts.get_heads() == [HEAD], "Unexpected migration graph")
        for item in reversed(list(scripts.walk_revisions(base="base", head=BASE))):
            apply_revision(conn, item.module)
        empty = conn.begin_nested()
        try:
            apply_revision(conn, migration)
            check_grants(conn)
        finally:
            empty.rollback()
        require(revision(conn) == BASE, "Empty seed rehearsal did not restore predecessor")
        # Synthetic future-provisioning fixture, not a new application workflow.
        for number in (1, 2):
            business = uuid4()
            conn.execute(sa.text("INSERT INTO public.businesses(id,name,status) VALUES (:id,:name,'active')"),
                         {"id": business, "name": f"Dashboard rehearsal {number}"})
            for name, owner in (("Owner", True), ("Custom", False)):
                conn.execute(sa.text("INSERT INTO public.roles(id,business_id,name,is_owner) VALUES (:id,:b,:name,:owner)"),
                             {"id": uuid4(), "b": business, "name": name, "owner": owner})
        apply_revision(conn, migration)
        require(revision(conn) == HEAD, "Fresh chain revision mismatch")
        check_grants(conn)
    print("PASS fresh: complete Alembic chain, empty and two-Owner seeds, custom roles excluded; rolled back")


def conflicting_case(conn, name):
    with rolled_back(conn):
        if name == "id-collision":
            conn.execute(sa.text("INSERT INTO public.permissions(id,name) VALUES (:id,'rehearsal.collision')"),
                         {"id": migration.PERMISSION_ID})
        elif name == "non-owner-grant":
            row = conn.execute(sa.text("SELECT business_id,id FROM public.roles WHERE NOT is_owner ORDER BY id LIMIT 1")).one_or_none()
            require(row is not None, "Conflict fixture needs a non-Owner role")
            conn.execute(sa.text("INSERT INTO public.permissions(id,name) VALUES (:id,'report.dashboard')"),
                         {"id": migration.PERMISSION_ID})
            conn.execute(sa.text("INSERT INTO public.role_permissions(business_id,role_id,permission_id) VALUES (:b,:r,:p)"),
                         {"b": row[0], "r": row[1], "p": migration.PERMISSION_ID})
        elif name == "platform-owner":
            actor = conn.execute(sa.text("""SELECT u.id FROM public.profiles u
                JOIN public.roles r ON r.id=u.role_id AND r.business_id=u.business_id
                WHERE r.is_owner ORDER BY u.id LIMIT 1""")).scalar_one()
            conn.execute(sa.text("UPDATE public.profiles SET is_platform_admin=true WHERE id=:id"), {"id": actor})
        else:
            raise RehearsalError("Unknown conflict fixture")
        before = fingerprint(conn)
        try:
            with conn.begin_nested():
                apply_revision(conn, migration)
        except DBAPIError as exc:
            require(getattr(exc.orig, "sqlstate", None) == "P0001"
                    and "Dashboard permission or Owner mapping conflict" in str(exc.orig),
                    "Migration failed for an unexpected reason")
        else:
            raise RehearsalError("Conflicting migration unexpectedly succeeded")
        require(revision(conn) == BASE and fingerprint(conn) == before, "Conflict was not atomic")
    print(f"PASS {name}: intended rejection, no partial changes; fixture rolled back")


def runtime_checks(engine, fixtures):
    pids = set()
    for business, actor, role in fixtures + fixtures[:1]:
        with engine.connect() as conn:
            verify_identity(conn, RUNTIME)
            require(conn.execute(sa.text("SELECT count(*) FROM public.role_permissions")).scalar_one() == 0,
                    "Missing context or reused connection leaked grants")
            pids.add(conn.execute(sa.text("SELECT pg_backend_pid()")).scalar_one())
            conn.execute(sa.text("SELECT set_config('app.actor_id',:a,true),set_config('app.business_id',:b,true)"),
                         {"a": str(actor), "b": str(business)})
            grants = conn.execute(sa.text("""SELECT rp.business_id,rp.role_id FROM public.role_permissions rp
                JOIN public.permissions p ON p.id=rp.permission_id WHERE p.name='report.dashboard'""")).all()
            require(grants == [(business, role)], "Runtime Owner grant or tenant isolation mismatch")
            other = next(row for row in fixtures if row[0] != business)
            require(conn.execute(sa.text("SELECT count(*) FROM public.roles WHERE business_id=:b"),
                                 {"b": other[0]}).scalar_one() == 0, "Foreign tenant roles visible")
            try:
                with conn.begin_nested():
                    conn.execute(sa.text("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
                        SELECT :b,:r,id FROM public.permissions WHERE name='report.dashboard'"""),
                                 {"b": other[0], "r": other[2]})
            except DBAPIError as exc:
                require(getattr(exc.orig, "sqlstate", None) == "42501", "Unexpected cross-tenant write denial")
            else:
                raise RehearsalError("Cross-tenant write was not rejected")
            conn.rollback()
    require(len(pids) == 1, "Runtime reuse check did not reuse one physical connection")
    print("PASS restricted runtime: two tenants, missing context, foreign read/write denial and pooled reuse")


def rehearse(migrator_engine, runtime_engine, verify_only=False):
    with migrator_engine.connect() as conn:
        verify_identity(conn, MIGRATOR)
        require(revision(conn) == (HEAD if verify_only else BASE), "Unexpected recovery starting revision")
        fixtures = conn.execute(sa.text("""SELECT DISTINCT ON (r.business_id) r.business_id,u.id,r.id
            FROM public.roles r JOIN public.profiles u ON u.role_id=r.id AND u.business_id=r.business_id
            JOIN public.businesses b ON b.id=r.business_id
            WHERE r.is_owner AND u.status='active' AND NOT u.is_platform_admin AND b.status='active'
            ORDER BY r.business_id,u.id""")).all()
        require(len(fixtures) >= 2, "Two active synthetic Owner tenants required")
        if verify_only:
            check_grants(conn)
            conn.rollback()
        else:
            require(conn.execute(sa.text("SELECT count(*) FROM public.permissions WHERE name='report.dashboard'")).scalar_one() == 0,
                    "Expected pre-dashboard restored baseline")
            baseline, metadata = fingerprint(conn), schema_signature(conn)
            conn.rollback()
            fresh_case(conn)
            for name in ("id-collision", "non-owner-grant", "platform-owner"):
                conflicting_case(conn, name)
            with rolled_back(conn):
                existing_id = uuid4()
                conn.execute(sa.text("INSERT INTO public.permissions(id,name) VALUES (:id,'report.dashboard')"), {"id": existing_id})
                apply_revision(conn, migration)
                check_grants(conn)
                require(conn.execute(sa.text("SELECT id FROM public.permissions WHERE name='report.dashboard'")).scalar_one() == existing_id,
                        "Existing permission identity was not preserved")
            print("PASS existing permission identity preserved; rolled back")
            for point in ("operations", "version"):
                try:
                    with rolled_back(conn):
                        apply_revision(conn, migration, fail_after=point)
                except RehearsalError as exc:
                    require(str(exc).startswith("Injected "), "Unexpected rollback failure")
                with conn.begin():
                    require(fingerprint(conn) == baseline and revision(conn) == BASE,
                            "Injected failure did not roll back data and revision")
                print(f"PASS atomic rollback after {point}")
            with conn.begin():
                require(fingerprint(conn) == baseline and schema_signature(conn) == metadata,
                        "Rehearsal cases changed restored baseline")
                old_grants = set(conn.execute(sa.text("SELECT business_id,role_id,permission_id FROM public.role_permissions")).all())
                old_permissions = set(conn.execute(sa.text("SELECT id,name FROM public.permissions")).all())
                apply_revision(conn, migration)
                check_grants(conn)
                once = fingerprint(conn)
                apply_revision(conn, migration)  # Seed repeat safety, not a second deployed revision.
                require(fingerprint(conn) == once, "Seed is not repeat-safe")
                require(old_grants <= set(conn.execute(sa.text("SELECT business_id,role_id,permission_id FROM public.role_permissions")).all())
                        and old_permissions <= set(conn.execute(sa.text("SELECT id,name FROM public.permissions")).all()),
                        "Existing grants or permissions changed")
                require(set(once) == set(baseline) and all(once[k] == baseline[k] for k in baseline
                        if k not in {"permissions", "role_permissions", "alembic_version"})
                        and schema_signature(conn) == metadata, "Unrelated rows or schema security changed")
            print("PASS populated: additive Owner grants, unchanged unrelated content/security; recovery committed at " + HEAD)
    runtime_checks(runtime_engine, fixtures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-database", required=True, choices=[DATABASE])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    engines = []
    try:
        for role in (MIGRATOR, RUNTIME):
            raw = URL.create("postgresql+psycopg", username=role,
                             password=getpass(f"Recovery {role} password: "), host=HOST, port=PORT, database=DATABASE)
            url = check_target(raw, role, args.confirm_database)
            engines.append(sa.create_engine(url, hide_parameters=True, pool_size=1, max_overflow=0,
                           connect_args={"sslmode": "disable", "connect_timeout": 5}))
        # Authenticate/validate both roles before any DDL or data writes.
        for engine, role in zip(engines, (MIGRATOR, RUNTIME)):
            with engine.connect() as conn:
                verify_identity(conn, role)
                conn.rollback()
        rehearse(*engines, verify_only=args.verify_only)
    finally:
        for engine in engines:
            engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        if isinstance(exc, DBAPIError):
            orig = exc.orig
            diag = getattr(orig, "diag", None)
            print("SQLSTATE:", getattr(orig, "sqlstate", None))
            for field in ("schema_name", "table_name", "column_name", "constraint_name"):
                print(field + ":", getattr(diag, field, None))
        # SQLAlchemy/driver exceptions may contain credentials or row values.
        raise SystemExit(f"BLOCKED: {exc if isinstance(exc, RehearsalError) else type(exc).__name__}; recovery may be at the new revision if post-commit verification failed") from None
