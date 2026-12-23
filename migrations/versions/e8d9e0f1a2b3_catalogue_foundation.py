"""REV-003 catalogue foundation.

Revision ID: e8d9e0f1a2b3
Revises: d7c8d9e0f1a2
"""

from alembic import op
import sqlalchemy as sa


revision = "e8d9e0f1a2b3"
down_revision = "d7c8d9e0f1a2"
branch_labels = None
depends_on = None

TABLES = ("brands", "units", "sizes", "colours")

ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"({ACTOR} IS NOT NULL AND business_id = {TENANT})"


def upgrade():
    op.execute("SET LOCAL row_security = off")

    op.execute("""
        LOCK TABLE public.categories, public.products
        IN SHARE ROW EXCLUSIVE MODE
    """)

    # Never silently rewrite historical barcodes.
    op.execute("""
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM public.products
                WHERE status = 'active'
                    AND barcode IS NOT NULL
                    AND btrim(barcode) <> ''
                GROUP BY business_id, btrim(barcode)
                HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Duplicate active barcodes require owner reconciliation';
            END IF;
        END $$
    """)

    for table in TABLES:
        op.create_table(
            table,
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column(
                "business_id", sa.Uuid(),
                sa.ForeignKey("businesses.id"),
                nullable=False,
            ),
            sa.Column("name", sa.String(100), nullable=False),
            sa.Column(
                "status", sa.String(50),
                nullable=False, server_default="active",
            ),
            sa.Column(
                "created_at", sa.DateTime(timezone=True),
                nullable=False, server_default=sa.func.now(),
            ),
            sa.Column(
                "updated_at", sa.DateTime(timezone=True),
                nullable=False, server_default=sa.func.now(),
            ),
            sa.UniqueConstraint(
                "business_id", "id",
                name=f"uq_{table}_business_id",
            ),
            sa.CheckConstraint(
                "name !~ '^[[:space:]]*$'",
                name=f"ck_{table}_name_nonblank",
            ),
            sa.CheckConstraint(
                "status IN ('active', 'archived')",
                name=f"ck_{table}_status",
            ),
        )

        op.create_index(
            f"uq_{table}_business_name",
            table,
            ["business_id", sa.text("lower(btrim(name))")],
            unique=True,
            schema="public",
        )

        op.execute(
            f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY"
        )

        op.execute(
            f"CREATE POLICY {table}_tenant_read "
            f"ON public.{table} FOR SELECT USING ({TENANT_ROW})"
        )

        op.execute(
            f"CREATE POLICY {table}_tenant_insert "
            f"ON public.{table} FOR INSERT WITH CHECK ({TENANT_ROW})"
        )

        op.execute(
            f"CREATE POLICY {table}_tenant_update "
            f"ON public.{table} FOR UPDATE "
            f"USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})"
        )

        op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC")

        op.execute(f"""
            DO $$ DECLARE r text; BEGIN
                FOREACH r IN ARRAY ARRAY[
                    'anon', 'authenticated', 'service_role',
                    'smb_pos_m0_runtime', 'm0_runtime'
                ] LOOP
                    IF EXISTS (
                        SELECT 1 FROM pg_roles WHERE rolname=r
                    ) THEN
                        EXECUTE format(
                            'REVOKE ALL ON public.{table} FROM %I', r
                        );
                        IF r IN (
                            'smb_pos_m0_runtime', 'm0_runtime'
                        ) THEN
                            EXECUTE format(
                                'GRANT SELECT, INSERT ON public.{table} TO %I',
                                r
                            );
                            EXECUTE format(
                                'GRANT UPDATE (name,status,updated_at)
                                 ON public.{table} TO %I', r
                            );
                        END IF;
                    END IF;
                END LOOP;
            END $$
        """)

    op.alter_column(
        "products", "category_id",
        existing_type=sa.Uuid(), nullable=True,
    )

    op.alter_column(
        "products", "barcode",
        existing_type=sa.String(100), nullable=True,
    )

    op.alter_column(
        "products", "low_stock_threshold",
        existing_type=sa.Integer(),
        type_=sa.Numeric(14, 3),
        existing_nullable=False,
    )

    for column, table in (
        ("brand_id", "brands"),
        ("unit_id", "units"),
        ("size_id", "sizes"),
        ("colour_id", "colours"),
    ):
        op.add_column(
            "products",
            sa.Column(column, sa.Uuid(), nullable=True),
        )

        op.create_foreign_key(
            f"fk_products_tenant_{column}",
            "products", table,
            ["business_id", column],
            ["business_id", "id"],
        )

        op.create_index(
            f"ix_products_business_{column}",
            "products",
            ["business_id", column],
        )

    op.add_column(
        "products",
        sa.Column("parent_product_id", sa.Uuid(), nullable=True),
    )

    op.add_column(
        "products",
        sa.Column(
            "variant_mode", sa.String(20),
            nullable=False, server_default="simple",
        ),
    )

    op.add_column(
        "products",
        sa.Column(
            "track_inventory", sa.Boolean(),
            nullable=False, server_default=sa.true(),
        ),
    )

    op.add_column(
        "products",
        sa.Column("description", sa.Text(), nullable=True),
    )

    for column in ("model_number", "manufacturer_reference"):
        op.add_column(
            "products",
            sa.Column(column, sa.String(100), nullable=True),
        )

    op.add_column(
        "products",
        sa.Column(
            "wholesale_price", sa.Numeric(12, 2),
            nullable=True,
        ),
    )

    op.create_check_constraint(
        "ck_products_wholesale_nonnegative",
        "products",
        "wholesale_price IS NULL OR wholesale_price >= 0",
    )

    op.create_index(
        "uq_products_business_active_barcode",
        "products",
        ["business_id", sa.text("btrim(barcode)")],
        unique=True,
        postgresql_where=sa.text(
            "status = 'active' AND barcode IS NOT NULL "
            "AND btrim(barcode) <> ''"
        ),
        schema="public",
    )

    # Variant activation remains disabled until the complete
    # parent/child integrity design is implemented.
    op.create_check_constraint(
        "ck_products_variant_foundation",
        "products",
        "parent_product_id IS NULL AND variant_mode = 'simple'",
    )

    # Non-stock products remain disabled until posting
    # services correctly enforce inventory tracking mode.
    op.create_check_constraint(
        "ck_products_tracking_foundation",
        "products",
        "track_inventory IS TRUE",
    )

    op.execute("""
        DO $$ DECLARE r text; BEGIN
            FOREACH r IN ARRAY ARRAY[
                'smb_pos_m0_runtime', 'm0_runtime'
            ] LOOP
                IF EXISTS (
                    SELECT 1 FROM pg_roles WHERE rolname=r
                ) THEN
                    EXECUTE format(
                        'GRANT UPDATE (
                            brand_id, unit_id, size_id, colour_id,
                            description, model_number,
                            manufacturer_reference, wholesale_price
                        ) ON public.products TO %I', r
                    );
                END IF;
            END LOOP;
        END $$
    """)


def downgrade():
    raise RuntimeError(
        "Catalogue downgrade requires reviewed restore "
        "or forward recovery"
    )
