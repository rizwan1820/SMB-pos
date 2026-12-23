"""REV-005 supplier reactivation permission."""

from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa


revision = "34e5ab9c7d21"
down_revision = "23d49a8b6e10"
branch_labels = None
depends_on = None

NAMESPACE = UUID("4522fc90-9d94-4818-98a6-f45facf76b0e")
PERMISSION = "suppliers.reactivate"


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("SET LOCAL row_security = off")

    op.execute("""
        LOCK TABLE public.roles,
            public.permissions,
            public.role_permissions
        IN SHARE ROW EXCLUSIVE MODE
    """)

    op.execute("""
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1
                FROM public.role_permissions rp
                JOIN public.permissions p
                    ON p.id = rp.permission_id
                JOIN public.roles r
                    ON r.id = rp.role_id
                    AND r.business_id = rp.business_id
                WHERE NOT r.is_owner
                    AND p.name = 'suppliers.reactivate'
            ) THEN
                RAISE EXCEPTION
                    'Existing reactivation grants require review';
            END IF;
        END $$
    """)

    op.execute(sa.text("""
        INSERT INTO public.permissions (id, name)
        VALUES (:id, :name)
        ON CONFLICT (name) DO NOTHING
    """).bindparams(
        id=uuid5(NAMESPACE, PERMISSION),
        name=PERMISSION,
    ))

    op.execute("""
        INSERT INTO public.role_permissions
            (business_id, role_id, permission_id)
        SELECT r.business_id, r.id, p.id
        FROM public.roles r
        CROSS JOIN public.permissions p
        WHERE r.is_owner
            AND p.name = 'suppliers.reactivate'
        ON CONFLICT DO NOTHING
    """)


def downgrade():
    raise RuntimeError(
        "Reactivation permission downgrade requires "
        "reviewed forward recovery"
    )
