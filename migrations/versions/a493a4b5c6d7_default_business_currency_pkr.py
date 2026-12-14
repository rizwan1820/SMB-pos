"""Default new business currency to PKR.

Revision ID: a493a4b5c6d7
Revises: f38293a4b5c6
"""

from alembic import op
import sqlalchemy as sa


revision = "a493a4b5c6d7"
down_revision = "f38293a4b5c6"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        "businesses",
        "currency",
        existing_type=sa.String(length=3),
        existing_nullable=False,
        server_default=sa.text("'PKR'"),
    )


def downgrade():
    op.alter_column(
        "businesses",
        "currency",
        existing_type=sa.String(length=3),
        existing_nullable=False,
        server_default=sa.text("'USD'"),
    )
