"""Read-only guarded schema/grant inventory for the M1.2 plan."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.m1_guarded_security_migrate import NEW_HEAD


def main():
    settings = load_test_settings()
    migrator = settings["M0_TEST_DATABASE_URL"]
    runtime = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migrator, "smb_pos_m0_migrator")
    verify_connection(runtime, "smb_pos_m0_runtime")
    engine = create_engine(make_url(migrator).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != NEW_HEAD:
                raise RuntimeError("Unexpected guarded revision")
            rows = conn.execute(text("""SELECT c.relname, pg_get_userbyid(c.relowner), c.relrowsecurity,
                has_table_privilege('smb_pos_m0_runtime', c.oid, 'SELECT'),
                has_table_privilege('smb_pos_m0_runtime', c.oid, 'INSERT'),
                has_table_privilege('smb_pos_m0_runtime', c.oid, 'UPDATE'),
                has_table_privilege('smb_pos_m0_runtime', c.oid, 'DELETE')
                FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind='r' ORDER BY c.relname""")).all()
            names = {r[0] for r in rows}
            if len(rows) != 23 or len(names) != 23:
                raise RuntimeError("Unexpected schema inventory")
            policies = conn.execute(text("SELECT tablename, cmd FROM pg_policies WHERE schemaname='public' ORDER BY tablename, cmd")).all()
            views = conn.execute(text("SELECT count(*) FROM pg_views WHERE schemaname='public'")).scalar_one()
            definers = conn.execute(text("""SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                WHERE n.nspname='public' AND p.prosecdef""")).scalar_one()
            relationships = conn.execute(text("""SELECT count(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace
                WHERE n.nspname='public' AND c.contype='f'""")).scalar_one()
            print(f"PASS guarded inventory: {len(rows)} tables, {len(policies)} policies, {relationships} FKs, {views} views, {definers} SECURITY DEFINER functions")
            for name, owner, rls, read, insert, update, delete in rows:
                print(f"TABLE {name}: owner={owner} rls={int(rls)} runtime=R{int(read)}C{int(insert)}U{int(update)}D{int(delete)}")
            print("POLICIES " + ", ".join(f"{name}:{cmd}" for name, cmd in policies))
            conn.rollback()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
