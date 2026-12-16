"""Constrain SKU recovery to the first available value; application pending approval.

Does not reset counters or modify applied seed migrations or product records.
Historical high-watermark seeds require a separately approved reconciliation.
"""
from alembic import op

revision = "d7c8d9e0f1a2"
down_revision = "c6b7c8d9e0f1"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.increment_only_product_sku()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE first_available bigint;
        BEGIN
            IF NEW.business_id IS DISTINCT FROM OLD.business_id
                OR NEW.last_value <= OLD.last_value THEN
                RAISE EXCEPTION 'Invalid product SKU counter advance';
            END IF;
            -- Ordinary allocation remains O(1), without a products query.
            IF NEW.last_value::numeric = OLD.last_value::numeric + 1 THEN
                RETURN NEW;
            END IF;
            WITH RECURSIVE candidates(number) AS (
                SELECT OLD.last_value + 1
                WHERE OLD.last_value < 9223372036854775807
                UNION ALL
                SELECT c.number + 1 FROM candidates c
                WHERE c.number < NEW.last_value AND EXISTS (
                    SELECT 1 FROM public.products p
                    WHERE p.business_id = OLD.business_id
                    AND lower(btrim(p.sku)) = 'sku-' ||
                        lpad(c.number::text, greatest(6, length(c.number::text)), '0')
                )
            )
            -- Every skipped value must be occupied. The target may have
            -- raced with a manual insert; the unique index handles that race.
            SELECT max(number) INTO first_available FROM candidates;
            IF first_available IS DISTINCT FROM NEW.last_value THEN
                RAISE EXCEPTION 'SKU recovery must select the first available value';
            END IF;
            RETURN NEW;
        END $$
    """)


def downgrade():
    raise RuntimeError("SKU counter guard rollback requires reviewed forward recovery")
