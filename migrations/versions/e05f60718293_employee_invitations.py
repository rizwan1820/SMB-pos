"""Tenant employee invitations and fail-closed seat capacity.

Revision ID: e05f60718293
Revises: d94e5f607182
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from uuid import UUID, uuid5


revision = "e05f60718293"
down_revision = "d94e5f607182"
branch_labels = None
depends_on = None

ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"({ACTOR} IS NOT NULL AND business_id={TENANT})"


def upgrade() -> None:
    invitation_permission = uuid5(UUID("4522fc90-9d94-4818-98a6-f45facf76b0e"), "users.invite")
    op.execute(sa.text("INSERT INTO public.permissions(id,name) VALUES (:id,'users.invite') ON CONFLICT (name) DO NOTHING")
               .bindparams(id=invitation_permission))
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r CROSS JOIN public.permissions p
        WHERE r.is_owner AND p.name='users.invite' ON CONFLICT DO NOTHING""")
    op.add_column("businesses", sa.Column("seat_cap", sa.Integer(), nullable=True))
    op.create_check_constraint("ck_businesses_seat_cap_positive", "businesses",
                               "seat_cap IS NULL OR seat_cap > 0")
    op.execute("DROP TRIGGER businesses_immutable_update ON public.businesses")
    op.execute("""CREATE FUNCTION public.guard_business_seat_cap_update() RETURNS trigger
        LANGUAGE plpgsql AS $$ BEGIN
            IF current_user NOT IN ('smb_pos_m0_migrator', 'm0_migrator') OR
               (to_jsonb(NEW) - 'seat_cap') IS DISTINCT FROM (to_jsonb(OLD) - 'seat_cap') THEN
                RAISE EXCEPTION 'Business record is immutable';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER businesses_immutable_update BEFORE UPDATE ON public.businesses
        FOR EACH ROW EXECUTE FUNCTION public.guard_business_seat_cap_update()""")
    for name, length in (("email", 320), ("phone", 50), ("designation", 100), ("address", 500)):
        op.add_column("profiles", sa.Column(name, sa.String(length), nullable=True))
    op.create_index("uq_profiles_business_email", "profiles",
                    ["business_id", sa.text("lower(email)")], unique=True,
                    postgresql_where=sa.text("email IS NOT NULL"))
    op.create_table(
        "employee_invitations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invited_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(50)),
        sa.Column("designation", sa.String(100)),
        sa.Column("address", sa.String(500)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("auth_user_id", postgresql.UUID(as_uuid=True)),
        sa.Column("activation_claim", postgresql.UUID(as_uuid=True)),
        sa.Column("reserved_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["business_id", "invited_by"],
                                ["profiles.business_id", "profiles.id"],
                                name="fk_employee_invitation_actor_tenant"),
        sa.ForeignKeyConstraint(["business_id", "role_id"],
                                ["roles.business_id", "roles.id"],
                                name="fk_employee_invitation_role_tenant"),
        sa.CheckConstraint("status IN ('reserved','dispatching','sent','needs_reconciliation','activating','active','expired')",
                           name="ck_employee_invitation_status"),
    )
    op.create_index("ix_employee_invitation_tenant_email", "employee_invitations",
                    ["business_id", "email"])
    op.create_index("uq_employee_invitation_pending_email", "employee_invitations",
                    ["business_id", "email"], unique=True,
                    postgresql_where=sa.text("status IN ('reserved','dispatching','sent','needs_reconciliation','activating')"))
    op.create_index("ix_employee_invitation_seats", "employee_invitations",
                    ["business_id", "reserved_until"],
                    postgresql_where=sa.text("status IN ('reserved','dispatching','sent','needs_reconciliation','activating')"))
    op.execute("ALTER TABLE public.employee_invitations ENABLE ROW LEVEL SECURITY")
    op.execute(f"""CREATE POLICY employee_invitations_read ON public.employee_invitations FOR SELECT USING
        ({TENANT_ROW} OR (auth_user_id={ACTOR} AND status IN ('sent','activating')
         AND reserved_until > now()))""")
    op.execute(f"CREATE POLICY employee_invitations_insert ON public.employee_invitations FOR INSERT WITH CHECK ({TENANT_ROW} AND invited_by={ACTOR})")
    op.execute(f"CREATE POLICY employee_invitations_update ON public.employee_invitations FOR UPDATE USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})")
    op.execute(f"""CREATE POLICY profiles_invited_insert ON public.profiles FOR INSERT WITH CHECK
        ({TENANT_ROW} AND id={ACTOR} AND status='active' AND is_platform_admin=false AND session_epoch=1 AND
         EXISTS (SELECT 1 FROM public.employee_invitations i WHERE i.business_id=profiles.business_id
             AND i.auth_user_id=profiles.id AND i.role_id=profiles.role_id
             AND i.email=lower(profiles.email) AND i.status='activating'
             AND i.reserved_until > now()))""")
    op.execute("""DO $$ DECLARE runtime_role text; BEGIN
        FOREACH runtime_role IN ARRAY ARRAY['smb_pos_m0_runtime','m0_runtime'] LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=runtime_role) THEN
                EXECUTE format('GRANT SELECT, INSERT ON public.employee_invitations TO %I', runtime_role);
                EXECUTE format('GRANT UPDATE (status,auth_user_id,activation_claim) ON public.employee_invitations TO %I', runtime_role);
                EXECUTE format('GRANT INSERT (id,business_id,role_id,name,email,phone,designation,address,status,is_platform_admin,session_epoch) ON public.profiles TO %I', runtime_role);
            END IF;
        END LOOP;
    END $$""")


def downgrade() -> None:
    raise RuntimeError("M1.3 invitation downgrade requires reviewed restore/recovery")
