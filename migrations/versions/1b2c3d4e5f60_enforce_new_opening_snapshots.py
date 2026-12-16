"""Enforce snapshots and finite values for new opening movements only.

Revision ID: 1b2c3d4e5f60
Revises: 0a1b2c3d4e5f
Owner approved 16 December 2026. Historical rows are never rewritten.
"""
from alembic import op

revision = "1b2c3d4e5f60"
down_revision = "0a1b2c3d4e5f"
branch_labels = None
depends_on = None

FUNCTION_SQL = """
CREATE FUNCTION public.require_opening_snapshot()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog
AS $function$
BEGIN
    IF NEW.movement_type = 'opening' THEN
        IF NEW.quantity IS NULL OR NEW.opening_unit_cost IS NULL
           OR NEW.effective_date IS NULL
           OR NEW.quantity::text IN ('NaN', 'Infinity', '-Infinity')
           OR NEW.opening_unit_cost::text IN ('NaN', 'Infinity', '-Infinity')
           OR NEW.quantity <= 0 OR NEW.opening_unit_cost < 0 THEN
            RAISE EXCEPTION 'New opening requires finite positive quantity, finite nonnegative cost and effective date'
                USING ERRCODE = '23514', CONSTRAINT = 'opening_snapshot_required';
        END IF;
    END IF;
    RETURN NEW;
END;
$function$;
"""


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("SET LOCAL statement_timeout = '30s'")
    op.execute(FUNCTION_SQL)
    op.execute("""
        CREATE TRIGGER require_opening_snapshot_insert
        BEFORE INSERT ON public.inventory_movements
        FOR EACH ROW EXECUTE FUNCTION public.require_opening_snapshot()
    """)


def downgrade():
    raise RuntimeError("Opening enforcement requires reviewed additive forward recovery")
