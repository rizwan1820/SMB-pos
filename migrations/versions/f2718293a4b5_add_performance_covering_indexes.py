"""Add benchmark-verified performance covering indexes."""

from alembic import op
import sqlalchemy as sa

revision = "f2718293a4b5"
down_revision = "f160718293a4"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")

    op.create_index(
        "ix_inventory_movements_business_product_cover",
        "inventory_movements",
        ["business_id", "product_id"],
        schema="public",
        postgresql_include=["quantity"],
    )

    op.create_index(
        "ix_orders_business_created_at",
        "orders",
        ["business_id", sa.text("created_at DESC")],
        schema="public",
        postgresql_include=["id"],
    )


def downgrade():
    op.drop_index(
        "ix_orders_business_created_at",
        table_name="orders",
        schema="public",
    )

    op.drop_index(
        "ix_inventory_movements_business_product_cover",
        table_name="inventory_movements",
        schema="public",
    )
