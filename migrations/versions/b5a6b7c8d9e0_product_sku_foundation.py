"""Tenant SKU uniqueness, automatic counters and product permissions."""

from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa


revision = "b5a6b7c8d9e0"
down_revision = "a493a4b5c6d7"
branch_labels = None
depends_on = None

NAMESPACE = UUID("4522fc90-9d94-4818-98a6-f45facf76b0e")
PERMISSIONS = ("products.create", "products.update")

ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"business_id={TENANT} AND {ACTOR} IS NOT NULL"


def upgrade():
    op.execute("SET LOCAL row_security = off")

    op.execute("""
        LOCK TABLE public.businesses, public.products,
        public.roles, public.permissions, public.role_permissions
        IN SHARE ROW EXCLUSIVE MODE
    """)

    op.execute("""DO $$ BEGIN
        IF EXISTS (
            SELECT 1 FROM public.products
            WHERE sku IS NULL OR sku ~ '^[[:space:]]*$'
        ) THEN
            RAISE EXCEPTION 'Blank historical SKU requires reconciliation';
        END IF;

        IF EXISTS (
            SELECT 1 FROM public.products
            GROUP BY business_id, lower(btrim(sku))
            HAVING count(*) > 1
        ) THEN
            RAISE EXCEPTION 'Duplicate tenant SKU requires reconciliation';
        END IF;

        IF EXISTS (
            SELECT 1 FROM public.role_permissions rp
            JOIN public.permissions p ON p.id=rp.permission_id
            JOIN public.roles r ON r.id=rp.role_id
                AND r.business_id=rp.business_id
            WHERE p.name IN ('products.create', 'products.update')
                AND NOT r.is_owner
        ) THEN
            RAISE EXCEPTION 'Existing product permission grants require review';
        END IF;
    END $$""")

    op.create_index(
        "uq_products_business_normalized_sku",
        "products",
        ["business_id", sa.text("lower(btrim(sku))")],
        unique=True,
        schema="public",
    )

    op.create_table(
        "product_sku_counters",
        sa.Column(
            "business_id",
            sa.Uuid(),
            sa.ForeignKey("businesses.id"),
            primary_key=True,
        ),
        sa.Column("last_value", sa.BigInteger(), nullable=False),
        sa.CheckConstraint(
            "last_value > 0",
            name="ck_product_sku_counter_positive",
        ),
    )

    # Seed counters from existing canonical automatic-format SKUs.
    # Manual SKU values are never rewritten.
    op.execute("""
        INSERT INTO public.product_sku_counters
            (business_id, last_value)
        SELECT business_id, max(number)::bigint
        FROM (
            SELECT business_id,
                substring(btrim(sku) from '[0-9]+$')::numeric AS number,
                substring(btrim(sku) from '[0-9]+$') AS suffix
            FROM public.products
            WHERE btrim(sku) ~* '^SKU-[0-9]+$'
        ) existing
        WHERE number BETWEEN 1 AND 9223372036854775807
            AND suffix = lpad(
                number::text,
                greatest(6, length(number::text)),
                '0'
            )
        GROUP BY business_id
    """)

    op.execute("""
        ALTER TABLE public.product_sku_counters
        ENABLE ROW LEVEL SECURITY
    """)
    op.execute("""
        ALTER TABLE public.product_sku_counters
        FORCE ROW LEVEL SECURITY
    """)
    op.execute("""
        REVOKE ALL ON public.product_sku_counters FROM PUBLIC
    """)

    op.execute(f"""
        CREATE POLICY sku_counter_read
        ON public.product_sku_counters
        FOR SELECT USING ({TENANT_ROW})
    """)
    op.execute(f"""
        CREATE POLICY sku_counter_first
        ON public.product_sku_counters
        FOR INSERT WITH CHECK ({TENANT_ROW} AND last_value=1)
    """)
    op.execute(f"""
        CREATE POLICY sku_counter_next
        ON public.product_sku_counters
        FOR UPDATE USING ({TENANT_ROW})
        WITH CHECK ({TENANT_ROW})
    """)

    op.execute("""CREATE FUNCTION public.increment_only_product_sku()
        RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.business_id IS DISTINCT FROM OLD.business_id
                OR NEW.last_value::numeric <> OLD.last_value::numeric + 1
            THEN
                RAISE EXCEPTION 'Invalid product SKU counter advance';
            END IF;
            RETURN NEW;
        END $$""")

    op.execute("""
        CREATE TRIGGER product_sku_increment_only
        BEFORE UPDATE ON public.product_sku_counters
        FOR EACH ROW
        EXECUTE FUNCTION public.increment_only_product_sku()
    """)

    op.execute("""DO $$ DECLARE r text; BEGIN
        FOREACH r IN ARRAY ARRAY[
            'anon', 'authenticated', 'service_role',
            'smb_pos_m0_runtime', 'm0_runtime'
        ] LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
                EXECUTE format(
                    'REVOKE ALL ON public.product_sku_counters FROM %I', r
                );
                IF r IN ('smb_pos_m0_runtime', 'm0_runtime') THEN
                    EXECUTE format(
                        'GRANT SELECT, INSERT (business_id,last_value),
                         UPDATE (last_value)
                         ON public.product_sku_counters TO %I', r
                    );
                END IF;
            END IF;
        END LOOP;
    END $$""")

    for name in PERMISSIONS:
        op.execute(sa.text("""
            INSERT INTO public.permissions(id,name)
            VALUES (:id,:name)
            ON CONFLICT(name) DO NOTHING
        """).bindparams(id=uuid5(NAMESPACE, name), name=name))

    op.execute("""
        INSERT INTO public.role_permissions
            (business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id
        FROM public.roles r CROSS JOIN public.permissions p
        WHERE r.is_owner
            AND p.name IN ('products.create', 'products.update')
        ON CONFLICT DO NOTHING
    """)


def downgrade():
    raise RuntimeError(
        "Product SKU downgrade requires reviewed restore or forward recovery"
    )
