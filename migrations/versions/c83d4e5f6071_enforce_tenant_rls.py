"""Enforce transaction-scoped tenant RLS after child-key expansion.

Revision ID: c83d4e5f6071
Revises: b72c3d4e5f60
Create Date: 2026-12-03
"""

from alembic import op

from migrations.versions.b72c3d4e5f60_tenant_consistent_keys import CHILD_PARENTS, LINKS


revision = "c83d4e5f6071"
down_revision = "b72c3d4e5f60"
branch_labels = None
depends_on = None


ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"({ACTOR} IS NOT NULL AND business_id = {TENANT})"
ROOT_ROW = f"({ACTOR} IS NOT NULL AND id = {TENANT})"
PROFILE_ROW = (f"({ACTOR} IS NOT NULL AND ((id = {ACTOR} AND status = 'active' AND "
               f"({TENANT} IS NULL OR business_id = {TENANT})) OR business_id = {TENANT}))")
GLOBAL_READ = f"({ACTOR} IS NOT NULL AND {TENANT} IS NOT NULL)"

TENANT_TABLES = (
    "roles", "categories", "products", "suppliers", "customers", "orders",
    "payments", "invoices", "inventory_movements", "stock_receipts", "returns",
    "refunds", "role_permissions", "product_suppliers", "order_items",
    "stock_receipt_items", "return_items",
)
MASTER_WRITERS = ("categories", "products", "suppliers", "customers")
INSERT_ONLY = (
    "orders", "payments", "invoices", "inventory_movements", "stock_receipts",
    "returns", "refunds", "product_suppliers", "order_items",
    "stock_receipt_items", "return_items",
)
LOCK_ONLY = ("businesses", "orders", "order_items")


def upgrade() -> None:
    # Reconcile rows written during the compatible nullable expand interval.
    # Only null keys are derived from their existing verified parent; an
    # explicitly conflicting tenant key is never repaired.
    for child, key, parent in CHILD_PARENTS:
        op.execute(f"""UPDATE public.{child} AS c SET business_id=p.business_id
            FROM public.{parent} AS p WHERE c.{key}=p.id AND c.business_id IS NULL""")
        op.execute(f"""DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM public.{child} WHERE business_id IS NULL) THEN
                RAISE EXCEPTION 'Tenant enforcement stopped: null key on {child}';
            END IF;
        END $$""")
    for child, key, parent in CHILD_PARENTS + LINKS:
        op.execute(f"""DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM public.{child} AS c
                       JOIN public.{parent} AS p ON c.{key}=p.id
                       WHERE c.business_id <> p.business_id) THEN
                RAISE EXCEPTION 'Tenant enforcement conflict: {child}.{key}';
            END IF;
        END $$""")
    for child, _, _ in CHILD_PARENTS:
        op.alter_column(child, "business_id", nullable=False)

    op.execute("""CREATE FUNCTION public.reject_locked_financial_update() RETURNS trigger
        LANGUAGE plpgsql AS $$ BEGIN
            RAISE EXCEPTION 'Locked record is immutable';
        END $$""")
    for table in LOCK_ONLY:
        op.execute(f"""CREATE TRIGGER {table}_immutable_update
            BEFORE UPDATE ON public.{table} FOR EACH ROW
            EXECUTE FUNCTION public.reject_locked_financial_update()""")

    for table in ("businesses", "profiles", "permissions") + TENANT_TABLES:
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY businesses_tenant_read ON public.businesses FOR SELECT USING ({ROOT_ROW})")
    op.execute(f"CREATE POLICY profiles_actor_or_tenant_read ON public.profiles FOR SELECT USING ({PROFILE_ROW})")
    op.execute(f"CREATE POLICY permissions_context_read ON public.permissions FOR SELECT USING ({GLOBAL_READ})")
    for table in TENANT_TABLES:
        op.execute(f"CREATE POLICY {table}_tenant_read ON public.{table} FOR SELECT USING ({TENANT_ROW})")
    for table in MASTER_WRITERS + INSERT_ONLY:
        op.execute(f"CREATE POLICY {table}_tenant_insert ON public.{table} FOR INSERT WITH CHECK ({TENANT_ROW})")
    for table in MASTER_WRITERS:
        op.execute(f"CREATE POLICY {table}_tenant_update ON public.{table} FOR UPDATE USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})")
    for table in LOCK_ONLY:
        predicate = ROOT_ROW if table == "businesses" else TENANT_ROW
        op.execute(f"CREATE POLICY {table}_lock_only ON public.{table} FOR UPDATE USING ({predicate}) WITH CHECK ({predicate})")


def downgrade() -> None:
    raise RuntimeError("Tenant RLS downgrade requires a reviewed restore/recovery operation")
