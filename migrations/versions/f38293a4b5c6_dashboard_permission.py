"""Provision dashboard access only to existing protected Owner roles.

Application enforcement and role catalogue must be deployed in the reviewed
cutover window. This migration must not be run against an unverified target.
"""
from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa

revision = "f38293a4b5c6"
down_revision = "f2718293a4b5"
branch_labels = None
depends_on = None

PERMISSION_ID = uuid5(UUID("4522fc90-9d94-4818-98a6-f45facf76b0e"), "report.dashboard")

# Shared with the separately authorized read-only preflight. No embedded data.
CONFLICT_SQL = """
    SELECT EXISTS (
        SELECT 1 FROM public.permissions
        WHERE id=:permission_id AND name <> 'report.dashboard'
    ) OR EXISTS (
        SELECT 1 FROM public.role_permissions rp
        LEFT JOIN public.roles r ON r.id=rp.role_id
        JOIN public.permissions p ON p.id=rp.permission_id
        WHERE p.name='report.dashboard'
          AND (r.id IS NULL OR NOT r.is_owner OR rp.business_id IS DISTINCT FROM r.business_id)
    ) OR EXISTS (
        SELECT 1 FROM public.roles r
        LEFT JOIN public.businesses b ON b.id=r.business_id
        WHERE r.is_owner AND (b.id IS NULL OR EXISTS (
            SELECT 1 FROM public.profiles u WHERE u.role_id=r.id
              AND (u.business_id IS DISTINCT FROM r.business_id OR u.is_platform_admin)
        ))
    )
"""


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("SET LOCAL row_security = off")  # Fail on filtered seed; no RLS policy is disabled.
    op.execute("LOCK TABLE public.businesses, public.roles, public.permissions, public.role_permissions, public.profiles IN SHARE ROW EXCLUSIVE MODE")
    # DO block keeps this guard executable in reviewed offline SQL as well.
    conflict = CONFLICT_SQL.replace(":permission_id", f"'{PERMISSION_ID}'::uuid")
    op.execute(f"DO $$ BEGIN IF ({conflict}) THEN RAISE EXCEPTION 'Dashboard permission or Owner mapping conflict requires review'; END IF; END $$")
    op.execute(sa.text("""INSERT INTO public.permissions(id,name)
        VALUES (:permission_id,'report.dashboard') ON CONFLICT(name) DO NOTHING""")
        .bindparams(permission_id=PERMISSION_ID))
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r
        CROSS JOIN public.permissions p
        WHERE r.is_owner AND p.name='report.dashboard'
        ON CONFLICT DO NOTHING""")


def downgrade():
    raise RuntimeError("Dashboard permission requires reviewed forward recovery; do not restore unprotected endpoints")
