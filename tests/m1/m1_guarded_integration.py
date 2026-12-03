"""Read-only M1.1 actor check against the pinned synthetic test project."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.auth.actor import resolve_actor
from app.database.tenant_context import bind_verified_actor
from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.foundation.m0_two_tenant_fixture import BUSINESSES
from tests.m1.link_test_profiles import ACCOUNTS
from migrations.versions.b72c3d4e5f60_tenant_consistent_keys import revision as NEW_HEAD


def main():
    settings = load_test_settings()
    migration_url = settings.get("M0_TEST_DATABASE_URL", "")
    verify_connection(migration_url, "smb_pos_m0_migrator")
    raw_url = settings.get("M0_TEST_RUNTIME_DATABASE_URL", "")
    identity = verify_connection(raw_url, "smb_pos_m0_runtime")
    migration_engine = create_engine(
        make_url(migration_url).set(drivername="postgresql+psycopg"),
        connect_args={"sslmode": "require", "connect_timeout": 8},
    )
    engine = create_engine(
        make_url(raw_url).set(drivername="postgresql+psycopg"),
        connect_args={"sslmode": "require", "connect_timeout": 8},
    )
    try:
        with migration_engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            conn.rollback()
        if revision != NEW_HEAD:
            raise RuntimeError("Unexpected disposable migration revision")
        with Session(engine) as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            for business_id, _, role_id, profile_id in BUSINESSES:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, profile_id)
                if actor.id != profile_id or actor.business_id != business_id or actor.role_id != role_id:
                    raise RuntimeError("Synthetic actor membership mismatch")
                db.rollback()
                db.execute(text("SET TRANSACTION READ ONLY"))
            for profile_id, _, business_id, role_id in ACCOUNTS:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, profile_id)
                if actor.id != profile_id or actor.business_id != business_id or actor.role_id != role_id:
                    raise RuntimeError("Browser actor membership mismatch")
                db.rollback()
                db.execute(text("SET TRANSACTION READ ONLY"))
            db.rollback()
        print(f"PASS: {identity['role']} read-only actor resolution for two fixture and two browser profiles across isolated synthetic businesses at {revision}")
    finally:
        engine.dispose()
        migration_engine.dispose()


if __name__ == "__main__":
    main()
