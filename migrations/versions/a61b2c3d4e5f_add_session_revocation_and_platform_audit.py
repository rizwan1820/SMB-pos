"""Add immutable security records for session revocation and platform access.

Revision ID: a61b2c3d4e5f
Revises: 8f1e2d3c4b5a
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision: str = "a61b2c3d4e5f"
down_revision: Union[str, Sequence[str], None] = "8f1e2d3c4b5a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "revoked_access_tokens",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("actor_id", UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.CheckConstraint("length(token_hash) = 64", name="ck_revoked_token_hash_length"),
    )
    op.create_index("ix_revoked_access_tokens_expires_at", "revoked_access_tokens", ["expires_at"])
    op.create_table(
        "platform_admin_access_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", UUID(as_uuid=True), nullable=False),
        sa.Column("operation", sa.String(120), nullable=False),
        sa.Column("target_business_id", UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
    )
    op.create_index("ix_platform_admin_access_actor_time", "platform_admin_access_events",
                    ["actor_id", "created_at"])

    # These are platform security tables, not tenant-owned business data.
    # Grants are intentionally separate and limited to the verified runtime role.
    op.execute("ALTER TABLE public.revoked_access_tokens ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.platform_admin_access_events ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY revoked_token_read ON public.revoked_access_tokens FOR SELECT USING (true)")
    op.execute("CREATE POLICY revoked_token_insert ON public.revoked_access_tokens FOR INSERT WITH CHECK (true)")
    op.execute("CREATE POLICY platform_access_insert ON public.platform_admin_access_events FOR INSERT WITH CHECK (true)")
    op.execute("""
        CREATE FUNCTION public.reject_security_history_change() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Security history is append-only';
        END $$
    """)
    op.execute("""
        CREATE TRIGGER revoked_access_tokens_immutable
        BEFORE UPDATE OR DELETE ON public.revoked_access_tokens
        FOR EACH ROW EXECUTE FUNCTION public.reject_security_history_change()
    """)
    op.execute("""
        CREATE TRIGGER platform_admin_access_events_immutable
        BEFORE UPDATE OR DELETE ON public.platform_admin_access_events
        FOR EACH ROW EXECUTE FUNCTION public.reject_security_history_change()
    """)


def downgrade() -> None:
    raise RuntimeError("Security history cannot be dropped by an automatic downgrade; restore or forward-fix with approval")
