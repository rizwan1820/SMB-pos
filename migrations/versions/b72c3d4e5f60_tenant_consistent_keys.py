"""Expand tenant keys and reject conflicting historical relationships.

Revision ID: b72c3d4e5f60
Revises: a61b2c3d4e5f
Create Date: 2026-12-02
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = "b72c3d4e5f60"
down_revision = "a61b2c3d4e5f"
branch_labels = None
depends_on = None


CHILD_PARENTS = (
    ("role_permissions", "role_id", "roles"),
    ("product_suppliers", "product_id", "products"),
    ("order_items", "order_id", "orders"),
    ("stock_receipt_items", "stock_receipt_id", "stock_receipts"),
    ("return_items", "return_id", "returns"),
)

LINKS = (
    ("profiles", "role_id", "roles"),
    ("products", "category_id", "categories"),
    ("product_suppliers", "supplier_id", "suppliers"),
    ("orders", "customer_id", "customers"),
    ("orders", "created_by", "profiles"),
    ("payments", "order_id", "orders"),
    ("invoices", "order_id", "orders"),
    ("inventory_movements", "product_id", "products"),
    ("inventory_movements", "stock_receipt_id", "stock_receipts"),
    ("inventory_movements", "stock_receipt_item_id", "stock_receipt_items"),
    ("inventory_movements", "created_by", "profiles"),
    ("stock_receipts", "supplier_id", "suppliers"),
    ("stock_receipts", "created_by", "profiles"),
    ("stock_receipt_items", "product_id", "products"),
    ("order_items", "product_id", "products"),
    ("returns", "order_id", "orders"),
    ("returns", "customer_id", "customers"),
    ("returns", "created_by", "profiles"),
    ("return_items", "order_item_id", "order_items"),
    ("return_items", "product_id", "products"),
    ("refunds", "return_id", "returns"),
    ("refunds", "order_id", "orders"),
)

TENANT_ID_TABLES = (
    "roles", "profiles", "categories", "products", "suppliers", "customers",
    "orders", "payments", "invoices", "inventory_movements", "stock_receipts",
    "returns", "refunds", "order_items", "stock_receipt_items", "return_items",
)


def upgrade() -> None:
    # All names below are static reviewed identifiers, not interpolated input.
    for child, key, parent in CHILD_PARENTS:
        op.add_column(child, sa.Column("business_id", UUID(as_uuid=True), nullable=True))
        op.execute(sa.text(f"UPDATE public.{child} AS c SET business_id=p.business_id FROM public.{parent} AS p WHERE c.{key}=p.id"))
        op.execute(f"""DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM public.{child} WHERE business_id IS NULL) THEN
                RAISE EXCEPTION 'Tenant backfill stopped: {child} has unresolved rows';
            END IF;
        END $$""")
        # Keep the expand revision compatible with old writers. The enforcement
        # revision requires all writers to populate this column, rechecks nulls,
        # and only then makes it NOT NULL alongside RLS activation.

    for child, key, parent in LINKS:
        op.execute(f"""DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM public.{child} AS c
                       JOIN public.{parent} AS p ON c.{key}=p.id
                       WHERE c.business_id <> p.business_id) THEN
                RAISE EXCEPTION 'Tenant relationship conflict: {child}.{key}';
            END IF;
        END $$""")

    for table in TENANT_ID_TABLES:
        op.create_unique_constraint(f"uq_{table}_business_id_id", table, ["business_id", "id"])
    for child, key, parent in CHILD_PARENTS + LINKS:
        op.create_foreign_key(f"fk_{child}_business_{key}", child, parent,
                              ["business_id", key], ["business_id", "id"])


def downgrade() -> None:
    for child, key, _ in reversed(CHILD_PARENTS + LINKS):
        op.drop_constraint(f"fk_{child}_business_{key}", child, type_="foreignkey")
    for table in reversed(TENANT_ID_TABLES):
        op.drop_constraint(f"uq_{table}_business_id_id", table, type_="unique")
    for child, _, _ in reversed(CHILD_PARENTS):
        op.drop_column(child, "business_id")
