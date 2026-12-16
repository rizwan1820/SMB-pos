"""Protected roles, session invalidation and tenant administration grants.

Revision ID: d94e5f607182
Revises: c83d4e5f6071
"""

from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "d94e5f607182"
down_revision = "c83d4e5f6071"
branch_labels = None
depends_on = None

NAMESPACE = UUID("4522fc90-9d94-4818-98a6-f45facf76b0e")
PERMISSIONS = (
    "users.read", "roles.read", "roles.manage", "users.assign_role", "users.deactivate",
)
ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"({ACTOR} IS NOT NULL AND business_id = {TENANT})"


def upgrade() -> None:
    op.add_column("roles", sa.Column("is_owner", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("profiles", sa.Column("session_epoch", sa.Integer(), nullable=False, server_default="1"))
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM public.roles WHERE lower(name)='owner'
                   GROUP BY business_id HAVING count(*) > 1) THEN
            RAISE EXCEPTION 'Duplicate Owner roles require explicit reconciliation';
        END IF;
    END $$""")
    op.execute("UPDATE public.roles SET is_owner=true WHERE lower(name)='owner'")
    op.create_index("uq_roles_one_owner_per_business", "roles", ["business_id"], unique=True,
                    postgresql_where=sa.text("is_owner"))
    op.create_index("uq_roles_name_per_business", "roles", ["business_id", sa.text("lower(name)")], unique=True)

    op.create_table(
        "app_sessions",
        sa.Column("session_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("epoch", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["business_id", "profile_id"], ["profiles.business_id", "profiles.id"],
                                name="fk_app_sessions_profile_tenant"),
    )
    op.create_index("ix_app_sessions_profile", "app_sessions", ["business_id", "profile_id"])
    op.create_table(
        "admin_audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("details", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["business_id", "actor_id"], ["profiles.business_id", "profiles.id"],
                                name="fk_admin_audit_actor_tenant"),
    )
    op.create_index("ix_admin_audit_tenant_time", "admin_audit_events", ["business_id", "created_at"])
    for table in ("app_sessions", "admin_audit_events"):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY app_sessions_actor_read ON public.app_sessions FOR SELECT USING ({TENANT_ROW} AND profile_id={ACTOR})")
    op.execute(f"CREATE POLICY app_sessions_actor_insert ON public.app_sessions FOR INSERT WITH CHECK ({TENANT_ROW} AND profile_id={ACTOR})")
    op.execute(f"CREATE POLICY admin_audit_tenant_read ON public.admin_audit_events FOR SELECT USING ({TENANT_ROW})")
    op.execute(f"CREATE POLICY admin_audit_actor_insert ON public.admin_audit_events FOR INSERT WITH CHECK ({TENANT_ROW} AND actor_id={ACTOR})")

    op.execute(f"CREATE POLICY profiles_tenant_update ON public.profiles FOR UPDATE USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})")
    op.execute(f"CREATE POLICY roles_tenant_insert ON public.roles FOR INSERT WITH CHECK ({TENANT_ROW} AND is_owner=false)")
    op.execute(f"CREATE POLICY roles_tenant_update ON public.roles FOR UPDATE USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})")
    op.execute(f"CREATE POLICY role_permissions_tenant_insert ON public.role_permissions FOR INSERT WITH CHECK ({TENANT_ROW})")
    op.execute(f"CREATE POLICY role_permissions_tenant_delete ON public.role_permissions FOR DELETE USING ({TENANT_ROW})")

    op.execute("""CREATE FUNCTION public.guard_profile_admin_update() RETURNS trigger
        LANGUAGE plpgsql SET search_path = public AS $$
        DECLARE old_owner boolean; new_owner boolean; actor_owner boolean;
        BEGIN
            IF NEW.business_id IS DISTINCT FROM OLD.business_id OR NEW.id IS DISTINCT FROM OLD.id THEN
                RAISE EXCEPTION 'Profile identity and tenant are immutable';
            END IF;
            IF OLD.is_platform_admin
               AND current_user <> pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='public.profiles'::regclass)) THEN
                RAISE EXCEPTION 'Platform identity is protected';
            END IF;
            IF current_user = pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='public.profiles'::regclass)) THEN
                IF NEW.role_id IS DISTINCT FROM OLD.role_id OR NEW.status IS DISTINCT FROM OLD.status THEN
                    NEW.session_epoch := OLD.session_epoch + 1;
                END IF;
                RETURN NEW;
            END IF;
            IF OLD.status <> 'active' AND
               (NEW.status IS DISTINCT FROM OLD.status OR NEW.role_id IS DISTINCT FROM OLD.role_id) THEN
                RAISE EXCEPTION 'Inactive membership changes require reviewed provisioning';
            END IF;
            IF NEW.role_id IS NOT DISTINCT FROM OLD.role_id AND NEW.status IS NOT DISTINCT FROM OLD.status THEN
                RETURN NEW;
            END IF;
            SELECT is_owner INTO old_owner FROM public.roles WHERE id=OLD.role_id AND business_id=OLD.business_id;
            SELECT is_owner INTO new_owner FROM public.roles WHERE id=NEW.role_id AND business_id=NEW.business_id;
            IF new_owner IS NULL THEN RAISE EXCEPTION 'Invalid tenant role'; END IF;
            IF old_owner OR new_owner THEN
                SELECT r.is_owner INTO actor_owner FROM public.profiles p JOIN public.roles r
                    ON r.id=p.role_id AND r.business_id=p.business_id
                    WHERE p.id=NULLIF(current_setting('app.actor_id',true),'')::uuid AND p.status='active';
                IF NOT coalesce(actor_owner,false) THEN RAISE EXCEPTION 'Owner changes require an active owner'; END IF;
            END IF;
            IF old_owner AND (NOT new_owner OR NEW.status <> 'active') AND OLD.status='active' THEN
                PERFORM 1 FROM public.businesses WHERE id=OLD.business_id FOR UPDATE;
                IF NOT FOUND THEN RAISE EXCEPTION 'Tenant lock unavailable'; END IF;
                IF NOT EXISTS (SELECT 1 FROM public.profiles p JOIN public.roles r
                    ON r.id=p.role_id AND r.business_id=p.business_id
                    WHERE p.business_id=OLD.business_id AND p.id<>OLD.id
                    AND p.status='active' AND r.is_owner) THEN
                    RAISE EXCEPTION 'Last active owner cannot be removed';
                END IF;
            END IF;
            NEW.session_epoch := OLD.session_epoch + 1;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER profiles_admin_update
        BEFORE UPDATE OF role_id,status ON public.profiles FOR EACH ROW
        EXECUTE FUNCTION public.guard_profile_admin_update()""")
    op.execute("""CREATE FUNCTION public.guard_profile_epoch_update() RETURNS trigger
        LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.session_epoch <> OLD.session_epoch + 1 THEN
                RAISE EXCEPTION 'Session epoch must increase by one';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER profiles_epoch_update
        BEFORE UPDATE OF session_epoch ON public.profiles FOR EACH ROW
        EXECUTE FUNCTION public.guard_profile_epoch_update()""")
    op.execute("""CREATE FUNCTION public.guard_owner_role_update() RETURNS trigger
        LANGUAGE plpgsql SET search_path = public AS $$ BEGIN
            IF OLD.is_owner AND current_user <> pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='public.roles'::regclass)) THEN
                RAISE EXCEPTION 'Owner template is protected';
            END IF;
            IF NEW.is_owner IS DISTINCT FROM OLD.is_owner
               AND current_user <> pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='public.roles'::regclass)) THEN
                RAISE EXCEPTION 'Owner marker requires reviewed migration';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER roles_owner_guard BEFORE UPDATE ON public.roles
        FOR EACH ROW EXECUTE FUNCTION public.guard_owner_role_update()""")
    op.execute("""CREATE FUNCTION public.guard_owner_permission_change() RETURNS trigger
        LANGUAGE plpgsql SET search_path = public AS $$
        DECLARE target_role uuid; BEGIN
            target_role := CASE WHEN TG_OP='DELETE' THEN OLD.role_id ELSE NEW.role_id END;
            IF EXISTS (SELECT 1 FROM public.roles WHERE id=target_role AND is_owner)
               AND current_user <> pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='public.roles'::regclass)) THEN
                RAISE EXCEPTION 'Owner permissions are protected';
            END IF;
            IF TG_OP='DELETE' THEN RETURN OLD; END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER role_permissions_owner_guard
        BEFORE INSERT OR DELETE ON public.role_permissions FOR EACH ROW
        EXECUTE FUNCTION public.guard_owner_permission_change()""")

    for name in PERMISSIONS:
        permission_id = uuid5(NAMESPACE, name)
        op.execute(sa.text("""INSERT INTO public.permissions(id,name) VALUES (:id,:name)
            ON CONFLICT (name) DO NOTHING""").bindparams(id=permission_id, name=name))
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r CROSS JOIN public.permissions p
        WHERE r.is_owner AND p.name IN ('users.read','roles.read','roles.manage','users.assign_role','users.deactivate')
        ON CONFLICT DO NOTHING""")
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r CROSS JOIN public.permissions p
        WHERE lower(r.name)='manager' AND p.name IN ('users.read','roles.read')
        ON CONFLICT DO NOTHING""")

    # The app role stays non-owner. Never grant profile creation, tenant/owner
    # marker edits, broad role updates, or audit/session deletion.
    op.execute("""DO $$ DECLARE runtime_role text; BEGIN
        FOREACH runtime_role IN ARRAY ARRAY['smb_pos_m0_runtime','m0_runtime'] LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=runtime_role) THEN
                EXECUTE format('GRANT UPDATE (role_id,status,session_epoch) ON public.profiles TO %I', runtime_role);
                EXECUTE format('GRANT INSERT (id,business_id,name) ON public.roles TO %I', runtime_role);
                EXECUTE format('GRANT UPDATE (name) ON public.roles TO %I', runtime_role);
                EXECUTE format('GRANT INSERT, DELETE ON public.role_permissions TO %I', runtime_role);
                EXECUTE format('GRANT SELECT, INSERT ON public.app_sessions TO %I', runtime_role);
                EXECUTE format('GRANT INSERT ON public.admin_audit_events TO %I', runtime_role);
            END IF;
        END LOOP;
    END $$""")


def downgrade() -> None:
    raise RuntimeError("M1.3 administration downgrade requires reviewed restore/recovery")
