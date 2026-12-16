"""Apply only the owner-approved synthetic browser-profile mapping on SMB-POS-TEST."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from uuid import NAMESPACE_URL, uuid5

from app.database.m0_test_guard import load_test_settings, verify_connection
from migrations.versions.d94e5f607182_m1_3_admin_foundation import PERMISSIONS
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    verify_connection(settings["M0_TEST_RUNTIME_DATABASE_URL"], "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.begin() as conn:
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "d94e5f607182":
                raise RuntimeError("Owner seed requires exact M1.3 revision")
            for actor_id, _, business_id, role_id in ACCOUNTS:
                row = conn.execute(text("""SELECT p.business_id,p.role_id,p.status,r.business_id,r.is_owner,p.is_platform_admin
                    FROM public.profiles p JOIN public.roles r ON r.id=p.role_id
                    WHERE p.id=:actor_id FOR UPDATE OF p,r"""), {"actor_id": actor_id}).one_or_none()
                if row != (business_id, role_id, "active", business_id, False, False):
                    raise RuntimeError("Owner-approved synthetic profile-role mapping changed")
                if conn.execute(text("SELECT count(*) FROM public.roles WHERE business_id=:business_id AND is_owner"),
                                {"business_id": business_id}).scalar_one() != 0:
                    raise RuntimeError("Existing Owner role requires review")
                if conn.execute(text("SELECT count(*) FROM public.roles WHERE business_id=:business_id AND lower(name)='owner'"),
                                {"business_id": business_id}).scalar_one() != 0:
                    raise RuntimeError("Owner name already exists")
            for actor_id, _, business_id, _ in ACCOUNTS:
                owner_role_id = uuid5(NAMESPACE_URL, f"smb-pos-m1-3-guarded-owner-{business_id}")
                conn.execute(text("""INSERT INTO public.roles(id,name,business_id,is_owner)
                    VALUES (:role_id,'Owner',:business_id,true)"""),
                    {"role_id": owner_role_id, "business_id": business_id})
                changed = conn.execute(text("""UPDATE public.profiles SET role_id=:role_id
                    WHERE id=:actor_id AND business_id=:business_id"""),
                    {"role_id": owner_role_id, "actor_id": actor_id, "business_id": business_id})
                if changed.rowcount != 1:
                    raise RuntimeError("Approved Owner profile reassignment failed")
                for permission in PERMISSIONS:
                    conn.execute(text("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
                        SELECT :business_id,:role_id,id FROM public.permissions WHERE name=:name
                        ON CONFLICT DO NOTHING"""),
                        {"business_id": business_id, "role_id": owner_role_id, "name": permission})
            if conn.execute(text("SELECT count(*) FROM public.roles WHERE is_owner")).scalar_one() != 2:
                raise RuntimeError("Owner marker count mismatch")
            for actor_id, _, business_id, _ in ACCOUNTS:
                grants = set(conn.execute(text("""SELECT p.name FROM public.profiles u
                    JOIN public.role_permissions rp ON rp.role_id=u.role_id AND rp.business_id=u.business_id
                    JOIN public.permissions p ON p.id=rp.permission_id
                    WHERE u.id=:actor_id AND u.business_id=:business_id"""),
                    {"actor_id": actor_id, "business_id": business_id}).scalars())
                if not set(PERMISSIONS) <= grants:
                    raise RuntimeError("Approved Owner grants are incomplete")
    finally:
        engine.dispose()
    print("PASS: exactly two approved browser profiles moved to dedicated Owner roles with five admin permissions; shared roles retained")


if __name__ == "__main__":
    main()
