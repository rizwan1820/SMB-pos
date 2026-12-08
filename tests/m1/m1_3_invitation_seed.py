"""Set only the two owner-approved SMB-POS-TEST synthetic seat caps."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.begin() as db:
            if db.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "e05f60718293":
                raise RuntimeError("Invitation migration revision mismatch")
            for actor_id, _, business_id, _ in ACCOUNTS:
                row = db.execute(text("""SELECT b.seat_cap,
                    count(*) FILTER (WHERE p.id=:actor_id AND p.status='active' AND r.is_owner)
                    FROM public.businesses b JOIN public.profiles p ON p.business_id=b.id
                    JOIN public.roles r ON r.id=p.role_id AND r.business_id=p.business_id
                    WHERE b.id=:business_id GROUP BY b.seat_cap"""),
                    {"actor_id": actor_id, "business_id": business_id}).one()
                if row != (None, 1):
                    raise RuntimeError("Seat seed requires unchanged synthetic Owner and unset cap")
                changed = db.execute(text("UPDATE public.businesses SET seat_cap=5 WHERE id=:business_id AND seat_cap IS NULL"),
                                     {"business_id": business_id})
                if changed.rowcount != 1:
                    raise RuntimeError("Synthetic seat cap was not set exactly once")
        print("PASS: exactly two approved synthetic SMB-POS-TEST businesses configured with five seats")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
