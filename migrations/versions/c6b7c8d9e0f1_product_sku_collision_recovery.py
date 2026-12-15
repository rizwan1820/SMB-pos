"""Permit monotonic product SKU counter recovery."""

from alembic import op


revision = "c6b7c8d9e0f1"
down_revision = "b5a6b7c8d9e0"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION
            public.increment_only_product_sku()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$ BEGIN
            IF NEW.business_id IS DISTINCT FROM OLD.business_id
                OR NEW.last_value <= OLD.last_value
            THEN
                RAISE EXCEPTION
                    'Invalid product SKU counter advance';
            END IF;

            RETURN NEW;
        END $$
    """)


def downgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION
            public.increment_only_product_sku()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$ BEGIN
            IF NEW.business_id IS DISTINCT FROM OLD.business_id
                OR NEW.last_value::numeric <>
                    OLD.last_value::numeric + 1
            THEN
                RAISE EXCEPTION
                    'Invalid product SKU counter advance';
            END IF;

            RETURN NEW;
        END $$
    """)
