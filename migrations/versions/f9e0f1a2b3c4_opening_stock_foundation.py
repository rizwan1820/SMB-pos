
"""Opening stock posting foundation.

Revision ID: f9e0f1a2b3c4
Revises: e8d9e0f1a2b3
"""
from uuid import UUID, uuid5
from alembic import op
import sqlalchemy as sa

revision = "f9e0f1a2b3c4"
down_revision = "e8d9e0f1a2b3"
branch_labels = None
depends_on = None

RESULT_CONSTRAINT = "\n(\n    operation = 'checkout'\n    AND opening_movement_id IS NULL\n    AND ((order_id IS NULL) = (result IS NULL))\n)\nOR\n(\n    operation IN ('opening_stock', 'product_with_opening')\n    AND order_id IS NULL\n    AND ((opening_movement_id IS NULL) = (result IS NULL))\n)\n"
SNAPSHOT_CONSTRAINT = "\n(opening_unit_cost IS NULL AND effective_date IS NULL)\nOR (\n    movement_type = 'opening'\n    AND opening_unit_cost IS NOT NULL\n    AND opening_unit_cost >= 0\n    AND effective_date IS NOT NULL\n    AND quantity > 0\n)\n"

PERMISSION_ID = uuid5(UUID("4522fc90-9d94-4818-98a6-f45facf76b0e"), "inventory.opening.post")

# Shared with the separately authorized read-only preflight. No embedded data.
CONFLICT_SQL = """
    SELECT EXISTS (
        SELECT 1 FROM public.permissions
        WHERE id=:permission_id AND name <> 'inventory.opening.post'
    ) OR EXISTS (
        SELECT 1 FROM public.role_permissions rp
        LEFT JOIN public.roles r ON r.id=rp.role_id
        JOIN public.permissions p ON p.id=rp.permission_id
        WHERE p.name='inventory.opening.post'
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


def provision_permission():
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("SET LOCAL row_security = off")  # Fail on filtered seed; no RLS policy is disabled.
    op.execute("LOCK TABLE public.businesses, public.roles, public.permissions, public.role_permissions, public.profiles IN SHARE ROW EXCLUSIVE MODE")
    # DO block keeps this guard executable in reviewed offline SQL as well.
    conflict = CONFLICT_SQL.replace(":permission_id", f"'{PERMISSION_ID}'::uuid")
    op.execute(f"DO $$ BEGIN IF ({conflict}) THEN RAISE EXCEPTION 'Opening stock permission or Owner mapping conflict requires review'; END IF; END $$")
    op.execute(sa.text("""INSERT INTO public.permissions(id,name)
        VALUES (:permission_id,'inventory.opening.post') ON CONFLICT(name) DO NOTHING""")
        .bindparams(permission_id=PERMISSION_ID))
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r
        CROSS JOIN public.permissions p
        WHERE r.is_owner AND p.name='inventory.opening.post'
        ON CONFLICT DO NOTHING""")



def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("SET LOCAL row_security = off")

    provision_permission()

    op.execute("""
        LOCK TABLE public.inventory_movements,
                   public.posting_requests
        IN SHARE ROW EXCLUSIVE MODE
    """)

    op.execute("""
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1
                FROM public.inventory_movements
                WHERE movement_type = 'opening'
                GROUP BY business_id, product_id
                HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION 'Duplicate historical opening stock requires review';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM public.inventory_movements
                WHERE movement_type = 'opening'
                  AND quantity <= 0
            ) THEN
                RAISE EXCEPTION 'Invalid historical opening quantity';
            END IF;
        END $$;
    """)

    op.add_column(
        "inventory_movements",
        sa.Column("opening_unit_cost", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "inventory_movements",
        sa.Column("effective_date", sa.Date(), nullable=True),
    )

    op.create_check_constraint(
        "ck_inventory_opening_snapshot",
        "inventory_movements",
        SNAPSHOT_CONSTRAINT,
    )

    op.create_index(
        "uq_inventory_single_opening",
        "inventory_movements",
        ["business_id", "product_id"],
        unique=True,
        postgresql_where=sa.text("movement_type = 'opening'"),
    )

    op.add_column(
        "posting_requests",
        sa.Column("opening_movement_id", sa.Uuid(), nullable=True),
    )

    # Constraint validation requires transaction-scoped owner access.
    # Runtime roles remain restricted and RLS remains enabled.
    op.execute(
        "ALTER TABLE public.posting_requests NO FORCE ROW LEVEL SECURITY"
    )

    op.create_foreign_key(
        "fk_posting_opening_movement",
        "posting_requests",
        "inventory_movements",
        ["business_id", "opening_movement_id"],
        ["business_id", "id"],
    )

    op.create_unique_constraint(
        "uq_posting_opening_movement",
        "posting_requests",
        ["business_id", "opening_movement_id"],
    )

    op.drop_constraint(
        "posting_requests_check",
        "posting_requests",
        type_="check",
    )

    op.create_check_constraint(
        "ck_posting_operation_result",
        "posting_requests",
        RESULT_CONSTRAINT,
    )

    op.execute(
        "ALTER TABLE public.posting_requests FORCE ROW LEVEL SECURITY"
    )


    actor_row = """
        business_id = NULLIF(
            current_setting('app.business_id', true), ''
        )::uuid
        AND actor_id = NULLIF(
            current_setting('app.actor_id', true), ''
        )::uuid
    """

    pending = """
        order_id IS NULL
        AND opening_movement_id IS NULL
        AND result IS NULL
    """

    op.execute("DROP POLICY posting_reserve ON public.posting_requests")
    op.execute("DROP POLICY posting_finish ON public.posting_requests")

    op.execute(f"""
        CREATE POLICY posting_reserve
        ON public.posting_requests FOR INSERT
        WITH CHECK (({actor_row}) AND ({pending}))
    """)

    op.execute(f"""
        CREATE POLICY posting_finish
        ON public.posting_requests FOR UPDATE
        USING (({actor_row}) AND ({pending}))
        WITH CHECK (({actor_row}) AND result IS NOT NULL)
    """)

    op.execute("""
        DO $$
        DECLARE r text;
        BEGIN
            FOREACH r IN ARRAY ARRAY[
                'smb_pos_m0_runtime', 'm0_runtime'
            ]
            LOOP
                IF EXISTS (
                    SELECT 1 FROM pg_roles WHERE rolname = r
                ) THEN
                    EXECUTE format(
                        'GRANT UPDATE (opening_movement_id)
                         ON public.posting_requests TO %I', r
                    );
                END IF;
            END LOOP;
        END $$;
    """)

def downgrade():
    raise RuntimeError(
        "Opening stock foundation requires reviewed forward recovery"
    )
