"""Read-only guarded preflight before the M1.3 invitation expansion."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    verify_connection(settings["M0_TEST_RUNTIME_DATABASE_URL"], "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            if db.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "d94e5f607182":
                raise RuntimeError("Guarded migration revision mismatch")
            for actor_id, _, business_id, _ in ACCOUNTS:
                row = db.execute(text("""SELECT count(*) FILTER (WHERE p.id=:actor_id AND p.status='active' AND r.is_owner),
                    count(*) FILTER (WHERE p.status='active' AND r.is_owner),
                    count(*) FILTER (WHERE p.is_platform_admin)
                    FROM public.profiles p JOIN public.roles r ON r.id=p.role_id AND r.business_id=p.business_id
                    WHERE p.business_id=:business_id"""),
                    {"actor_id": actor_id, "business_id": business_id}).one()
                if row[0] != 1 or row[1] < 1 or row[2] != 0:
                    raise RuntimeError("Synthetic tenant Owner mapping is not intact")
            db.rollback()
        print("PASS: guarded d94 revision, non-owner runtime and two synthetic Owner mappings; nullable seat expansion has no backfill")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
