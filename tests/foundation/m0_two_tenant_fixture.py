"""Create synthetic M0 fixture only after the test-project guard passes."""

from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection


BUSINESSES = (
    (UUID("11111111-1111-4111-8111-111111111111"), "M0 Synthetic Tenant A",
     UUID("11111111-1111-4111-8111-111111111112"), UUID("11111111-1111-4111-8111-111111111113")),
    (UUID("22222222-2222-4222-8222-222222222221"), "M0 Synthetic Tenant B",
     UUID("22222222-2222-4222-8222-222222222222"), UUID("22222222-2222-4222-8222-222222222223")),
)


def seed() -> None:
    settings = load_test_settings()
    raw_url = settings.get("M0_TEST_DATABASE_URL", "")
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.begin() as conn:
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            if revision != "8f1e2d3c4b5a":
                raise M0GuardError("Test schema is not at the inspected Alembic head")
            for business_id, name, role_id, profile_id in BUSINESSES:
                conn.execute(text("""INSERT INTO businesses (id, name, status, currency)
                    VALUES (:id, :name, 'active', 'PKR') ON CONFLICT (id) DO NOTHING"""),
                    {"id": business_id, "name": name})
                conn.execute(text("""INSERT INTO roles (id, name, business_id)
                    VALUES (:id, 'M0 synthetic cashier', :business_id)
                    ON CONFLICT (id) DO NOTHING"""),
                    {"id": role_id, "business_id": business_id})
                conn.execute(text("""INSERT INTO profiles (id, name, business_id, role_id, status)
                    VALUES (:id, 'M0 synthetic user', :business_id, :role_id, 'active')
                    ON CONFLICT (id) DO NOTHING"""),
                    {"id": profile_id, "business_id": business_id, "role_id": role_id})
        print("PASS: two synthetic businesses, roles and profiles seeded in verified M0 project")
    except M0GuardError:
        raise
    except Exception:
        raise M0GuardError("Synthetic fixture failed; transaction rolled back") from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
