"""REV005 master data idempotency foundation."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "01c58d37578a"
down_revision = "12b38fec0ced"
branch_labels = None
depends_on = None

ACTOR_ROW = """
    business_id = NULLIF(
        current_setting('app.business_id', true), ''
    )::uuid
    AND actor_id = NULLIF(
        current_setting('app.actor_id', true), ''
    )::uuid
"""


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")

    op.create_table(
        "master_data_requests",
        sa.Column("business_id", sa.Uuid(), primary_key=True),
        sa.Column("actor_id", sa.Uuid(), primary_key=True),
        sa.Column("operation", sa.String(64), primary_key=True),
        sa.Column("request_key", sa.Uuid(), primary_key=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("result", JSONB(none_as_null=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["business_id", "actor_id"],
            ["profiles.business_id", "profiles.id"],
            name="fk_master_data_request_actor",
        ),
        sa.CheckConstraint(
            "operation IN ('supplier_create', 'supplier_category_create')",
            name="ck_master_data_request_operation",
        ),
        sa.CheckConstraint(
            "length(fingerprint) = 64",
            name="ck_master_data_request_fingerprint",
        ),
    )

    op.execute("""
        ALTER TABLE public.master_data_requests
        ENABLE ROW LEVEL SECURITY
    """)

    op.execute("""
        ALTER TABLE public.master_data_requests
        FORCE ROW LEVEL SECURITY
    """)

    op.execute(f"""
        CREATE POLICY master_data_request_read
        ON public.master_data_requests
        FOR SELECT USING ({ACTOR_ROW})
    """)

    op.execute(f"""
        CREATE POLICY master_data_request_reserve
        ON public.master_data_requests
        FOR INSERT WITH CHECK (
            ({ACTOR_ROW}) AND result IS NULL
        )
    """)

    op.execute(f"""
        CREATE POLICY master_data_request_complete
        ON public.master_data_requests
        FOR UPDATE
        USING (({ACTOR_ROW}) AND result IS NULL)
        WITH CHECK (({ACTOR_ROW}) AND result IS NOT NULL)
    """)

    op.execute("""
        REVOKE ALL ON public.master_data_requests FROM PUBLIC
    """)

    op.execute("""
        DO $$
        DECLARE r text;
        BEGIN
            FOREACH r IN ARRAY ARRAY[
                'anon',
                'authenticated',
                'service_role',
                'smb_pos_m0_runtime',
                'm0_runtime'
            ]
            LOOP
                IF EXISTS (
                    SELECT 1 FROM pg_roles WHERE rolname = r
                ) THEN
                    EXECUTE format(
                        'REVOKE ALL ON public.master_data_requests FROM %I',
                        r
                    );

                    IF r IN (
                        'smb_pos_m0_runtime', 'm0_runtime'
                    ) THEN
                        EXECUTE format(
                            'GRANT SELECT,
                            INSERT (
                                business_id, actor_id, operation,
                                request_key, fingerprint
                            ),
                            UPDATE (result)
                            ON public.master_data_requests TO %I',
                            r
                        );
                    END IF;
                END IF;
            END LOOP;
        END $$;
    """)


def downgrade():
    raise RuntimeError(
        "Master data idempotency requires reviewed forward recovery"
    )
