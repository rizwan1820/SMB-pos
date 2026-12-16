"""Business timezone foundation.

Revision ID: 0a1b2c3d4e5f
Revises: f9e0f1a2b3c4
"""

from alembic import op
import sqlalchemy as sa


revision = "0a1b2c3d4e5f"
down_revision = "f9e0f1a2b3c4"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")

    op.add_column(
        "businesses",
        sa.Column(
            "timezone",
            sa.String(length=100),
            nullable=False,
            server_default=sa.text("'Asia/Karachi'"),
        ),
    )


def downgrade():
    raise RuntimeError(
        "Business timezone downgrade requires reviewed recovery"
    )
