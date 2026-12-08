"""Read-only post-upgrade check on guarded SMB-POS-TEST."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from migrations.versions.b72c3d4e5f60_tenant_consistent_keys import CHILD_PARENTS, LINKS
from tests.foundation.m0_two_tenant_fixture import BUSINESSES


def main() -> None:
    settings = load_test_settings()
    migrator = settings["M0_TEST_DATABASE_URL"]
    runtime = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migrator, "smb_pos_m0_migrator")
    verify_connection(runtime, "smb_pos_m0_runtime")
    engine = create_engine(make_url(migrator).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "b72c3d4e5f60":
                raise RuntimeError("Unexpected guarded M1.2 expand revision")
            rows = conn.execute(text("""SELECT b.id,r.id,p.id FROM public.businesses b
                JOIN public.roles r ON r.business_id=b.id
                JOIN public.profiles p ON p.business_id=b.id AND p.role_id=r.id""")).all()
            if len(rows) != 4 or not {(b, r, p) for b, _, r, p in BUSINESSES}.issubset({tuple(row) for row in rows}):
                raise RuntimeError("Guarded synthetic tenant relationships changed")
            definitions = dict(conn.execute(text("""SELECT conname,pg_get_constraintdef(oid)
                FROM pg_constraint WHERE contype='f' AND conname LIKE 'fk_%_business_%'""")).all())
            if len(definitions) != 27:
                raise RuntimeError("Tenant-consistent FK count mismatch")
            for child, key, parent in CHILD_PARENTS + LINKS:
                expected = f"FOREIGN KEY (business_id, {key}) REFERENCES {parent}(business_id, id)"
                if expected not in definitions.get(f"fk_{child}_business_{key}", ""):
                    raise RuntimeError(f"Tenant-consistent FK missing: {child}.{key}")
            for child, _, _ in CHILD_PARENTS:
                if conn.execute(text(f"SELECT count(*) FROM public.{child} WHERE business_id IS NULL")).scalar_one():
                    raise RuntimeError(f"Unbackfilled tenant rows: {child}")
            conn.rollback()
    finally:
        engine.dispose()
    print("PASS: guarded M1.2 expand revision, fixture relationships and 27 composite FKs; RLS NOT YET ACTIVE")


if __name__ == "__main__":
    main()
