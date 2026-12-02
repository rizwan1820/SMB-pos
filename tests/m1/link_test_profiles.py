"""Guarded linking after owner verification of Auth users in SMB-POS-TEST."""

import argparse
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection


ACCOUNTS = (
    (UUID("19d25072-43bb-45af-89d2-fc4f63065f0c"), "M1 Browser Tenant A",
     UUID("11111111-1111-4111-8111-111111111111"), UUID("11111111-1111-4111-8111-111111111112")),
    (UUID("9aacfaf2-b2aa-4cc5-a1bd-2e3a538673d5"), "M1 Browser Tenant B",
     UUID("22222222-2222-4222-8222-222222222221"), UUID("22222222-2222-4222-8222-222222222222")),
)


def validate(conn, *, expect_profiles: bool) -> None:
    identity = conn.execute(text("SELECT current_database(), current_user, current_setting('server_version')")).one()
    if identity[0] != "postgres" or identity[1] != "smb_pos_m0_migrator" or not identity[2].startswith("17."):
        raise RuntimeError("Disposable target identity mismatch")
    revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()
    if revision != "8f1e2d3c4b5a":
        raise RuntimeError("Unexpected test schema revision")
    for auth_id, _, business_id, role_id in ACCOUNTS:
        mapping = conn.execute(text("""
            SELECT b.status, r.business_id
            FROM public.businesses b
            JOIN public.roles r ON r.business_id = b.id
            WHERE b.id = :business_id AND r.id = :role_id
        """), {"business_id": business_id, "role_id": role_id}).one_or_none()
        if mapping is None or mapping[0] != "active" or mapping[1] != business_id:
            raise RuntimeError("Synthetic business or role mapping is invalid")
        profile = conn.execute(text("""
            SELECT business_id, role_id, status, is_platform_admin
            FROM public.profiles WHERE id = :id
        """), {"id": auth_id}).one_or_none()
        if expect_profiles:
            if profile is None or tuple(profile) != (business_id, role_id, "active", False):
                raise RuntimeError("Inserted profile verification failed")
        elif profile is not None:
            raise RuntimeError("Auth user already has a profile; no changes made")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Insert exactly the two checked profiles")
    parser.add_argument("--auth-confirmed-by-owner", action="store_true",
                        help="Owner verified both UUIDs and confirmed=true in SMB-POS-TEST SQL Editor")
    args = parser.parse_args()
    if not args.auth_confirmed_by_owner:
        raise RuntimeError("Explicit owner Auth verification evidence flag is required")
    settings = load_test_settings()
    raw_url = settings.get("M0_TEST_DATABASE_URL", "")
    verified = verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(
        make_url(raw_url).set(drivername="postgresql+psycopg"),
        connect_args={"sslmode": "require", "connect_timeout": 8},
    )
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            validate(conn, expect_profiles=False)
            conn.rollback()
        print(f"PASS preflight: {verified['role']} at PostgreSQL {verified['version']}; fixture mappings and empty target profiles")
        print("Auth UUIDs and confirmation status: owner-verified in SMB-POS-TEST SQL Editor; not queried by migrator")
        if not args.apply:
            return
        with engine.begin() as conn:
            validate(conn, expect_profiles=False)
            for auth_id, name, business_id, role_id in ACCOUNTS:
                conn.execute(text("""
                    INSERT INTO public.profiles
                        (id, name, business_id, role_id, status, is_platform_admin)
                    VALUES (:id, :name, :business_id, :role_id, 'active', false)
                """), {"id": auth_id, "name": name, "business_id": business_id, "role_id": role_id})
            validate(conn, expect_profiles=True)
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            validate(conn, expect_profiles=True)
            conn.rollback()
        print("PASS insert: exactly two synthetic active non-admin profiles linked and verified after commit")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
