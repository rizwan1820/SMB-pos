"""Permanent tenant-scoped supplier codes; no API/model serialization change.

Revision ID: 23d49a8b6e10
Revises: 01c58d37578a
Owner-authorized REV-005.B.3.8.1, 18 December 2026.
"""
from alembic import op

revision = "23d49a8b6e10"
down_revision = "01c58d37578a"
branch_labels = None
depends_on = None

TENANT = """business_id = NULLIF(current_setting('app.business_id', true), '')::uuid
    AND NULLIF(current_setting('app.actor_id', true), '')::uuid IS NOT NULL"""


def upgrade():
    op.execute("SET LOCAL lock_timeout = '3s'")
    # Existing migrators have no CREATEROLE: use their existing restricted
    # ownership, not a new role or runtime membership in a privileged role.
    op.execute("""
        DO $$ DECLARE r text; BEGIN
            IF current_user NOT IN ('smb_pos_m0_migrator','m0_migrator')
               OR NOT EXISTS (
                   SELECT 1 FROM pg_roles WHERE rolname=current_user
                   AND NOT (rolsuper OR rolbypassrls OR rolcreaterole
                            OR rolcreatedb OR rolreplication)
               ) OR current_user <> pg_get_userbyid(
                   (SELECT relowner FROM pg_class WHERE oid='public.suppliers'::regclass)
               ) THEN
                RAISE EXCEPTION 'Restricted supplier-owner migrator required';
            END IF;
            IF NOT has_table_privilege(current_user,'public.profiles','SELECT')
               OR NOT has_table_privilege(current_user,'public.businesses','SELECT') THEN
                RAISE EXCEPTION 'Allocator owner requires identity-table SELECT';
            END IF;
            FOREACH r IN ARRAY ARRAY['smb_pos_m0_runtime','m0_runtime'] LOOP
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
                    IF pg_has_role(r,current_user,'MEMBER')
                       OR EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r
                           AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication))
                       OR has_table_privilege(r,'public.suppliers','TRIGGER')
                       OR has_schema_privilege(r,'public','CREATE') THEN
                        RAISE EXCEPTION 'Runtime privileges incompatible with trigger-only allocation';
                    END IF;
                END IF;
            END LOOP;
        END $$
    """)
    # Fail closed rather than seed from an RLS-filtered subset. Under the
    # exclusive lock, only the verified table owner bypasses supplier RLS.
    # RLS stays enabled for other roles; PostgreSQL transactional DDL restores
    # the original FORCE state on any failure. Never commit this window.
    op.execute("SET LOCAL row_security = off")
    op.execute("LOCK TABLE public.suppliers IN ACCESS EXCLUSIVE MODE")
    op.execute("ALTER TABLE public.suppliers NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.suppliers ADD COLUMN supplier_code varchar(23)")
    op.execute("""
        CREATE TABLE public.supplier_code_counters (
            business_id uuid PRIMARY KEY REFERENCES public.businesses(id),
            last_value bigint NOT NULL CHECK (last_value >= 1)
        )
    """)
    # One-time numbering only. No status predicate: archived codes stay reserved.
    op.execute("""
        WITH numbered AS (
            SELECT id, business_id,
                   row_number() OVER (
                       PARTITION BY business_id ORDER BY created_at NULLS LAST, id
                   ) AS number
            FROM public.suppliers
        )
        UPDATE public.suppliers AS s
        SET supplier_code = 'SUP-' || lpad(n.number::text,
            greatest(6, length(n.number::text)), '0')
        FROM numbered AS n
        WHERE s.business_id = n.business_id AND s.id = n.id
    """)
    op.execute("""
        INSERT INTO public.supplier_code_counters (business_id, last_value)
        SELECT business_id, count(*) FROM public.suppliers GROUP BY business_id
    """)
    op.execute("ALTER TABLE public.suppliers FORCE ROW LEVEL SECURITY")
    op.execute("""
        ALTER TABLE public.suppliers
            ALTER COLUMN supplier_code SET NOT NULL,
            ADD CONSTRAINT uq_suppliers_business_code UNIQUE (business_id, supplier_code),
            ADD CONSTRAINT ck_suppliers_code_format
                CHECK (supplier_code ~ '^SUP-[0-9]{6,19}$')
    """)
    op.execute("""
        CREATE FUNCTION public.allocate_supplier_code()
        RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
        SET search_path = pg_catalog
        SET row_security = on AS $$
        DECLARE allocated bigint;
                tenant_id uuid;
                actor_id uuid;
        BEGIN
            IF TG_RELID <> 'public.suppliers'::regclass
               OR TG_OP <> 'INSERT' OR TG_WHEN <> 'BEFORE' OR TG_LEVEL <> 'ROW'
               OR TG_NAME <> 'suppliers_allocate_code' OR pg_trigger_depth() <> 1 THEN
                RAISE EXCEPTION 'Supplier allocation trigger context required' USING ERRCODE='42501';
            END IF;
            tenant_id := NULLIF(current_setting('app.business_id', true), '')::uuid;
            actor_id := NULLIF(current_setting('app.actor_id', true), '')::uuid;
            IF tenant_id IS NULL OR actor_id IS NULL
               OR NEW.business_id IS DISTINCT FROM tenant_id THEN
                RAISE EXCEPTION 'Supplier allocation tenant context required' USING ERRCODE='42501';
            END IF;
            -- SECURITY DEFINER does not turn the caller's tenant setting into
            -- proof of membership. Authorization/epoch checks remain in the
            -- registration transaction; require a matching active actor here.
            -- Existing profile/business SELECT policies admit these exact
            -- actor/tenant rows even when those tables use FORCE RLS.
            IF NOT EXISTS (
                SELECT 1 FROM public.profiles AS p
                JOIN public.businesses AS b ON b.id=p.business_id
                WHERE p.id=actor_id AND p.business_id = tenant_id
                  AND p.status='active' AND NOT p.is_platform_admin AND b.status='active'
            ) THEN
                RAISE EXCEPTION 'Supplier allocation actor unavailable' USING ERRCODE='42501';
            END IF;
            IF NEW.supplier_code IS NOT NULL THEN
                RAISE EXCEPTION 'Supplier code is database generated' USING ERRCODE='23514';
            END IF;
            INSERT INTO public.supplier_code_counters (business_id,last_value)
            VALUES (NEW.business_id,1)
            ON CONFLICT (business_id) DO UPDATE
                SET last_value = public.supplier_code_counters.last_value + 1
                WHERE public.supplier_code_counters.last_value < 9223372036854775807
            RETURNING last_value INTO allocated;
            IF allocated IS NULL THEN
                RAISE EXCEPTION 'Supplier code sequence exhausted' USING ERRCODE='22003';
            END IF;
            NEW.supplier_code := 'SUP-' || lpad(allocated::text,
                greatest(6,length(allocated::text)), '0');
            RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE FUNCTION public.protect_supplier_code()
        RETURNS trigger LANGUAGE plpgsql SECURITY INVOKER
        SET search_path = pg_catalog AS $$
        BEGIN
            IF TG_OP IN ('DELETE','TRUNCATE') THEN
                RAISE EXCEPTION 'Supplier codes are permanently reserved; archive suppliers'
                    USING ERRCODE='23514';
            END IF;
            IF NEW.supplier_code IS DISTINCT FROM OLD.supplier_code
               OR NEW.business_id IS DISTINCT FROM OLD.business_id
               OR NEW.id IS DISTINCT FROM OLD.id THEN
                RAISE EXCEPTION 'Supplier code and identity are immutable' USING ERRCODE='23514';
            END IF;
            RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE FUNCTION public.protect_supplier_code_counter()
        RETURNS trigger LANGUAGE plpgsql SECURITY INVOKER
        SET search_path = pg_catalog AS $$
        BEGIN
            IF TG_OP IN ('DELETE','TRUNCATE') THEN
                RAISE EXCEPTION 'Supplier code counters cannot be removed' USING ERRCODE='23514';
            END IF;
            IF NEW.business_id IS DISTINCT FROM OLD.business_id
               OR NEW.last_value::numeric <> OLD.last_value::numeric + 1 THEN
                RAISE EXCEPTION 'Supplier code counter must advance by one' USING ERRCODE='23514';
            END IF;
            RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER suppliers_allocate_code BEFORE INSERT ON public.suppliers
        FOR EACH ROW EXECUTE FUNCTION public.allocate_supplier_code()
    """)
    op.execute("""
        CREATE TRIGGER suppliers_protect_code BEFORE UPDATE OR DELETE ON public.suppliers
        FOR EACH ROW EXECUTE FUNCTION public.protect_supplier_code()
    """)
    op.execute("""
        CREATE TRIGGER suppliers_no_truncate BEFORE TRUNCATE ON public.suppliers
        FOR EACH STATEMENT EXECUTE FUNCTION public.protect_supplier_code()
    """)
    op.execute("""
        CREATE TRIGGER supplier_counter_monotonic BEFORE UPDATE OR DELETE ON public.supplier_code_counters
        FOR EACH ROW EXECUTE FUNCTION public.protect_supplier_code_counter()
    """)
    op.execute("""
        CREATE TRIGGER supplier_counter_no_truncate BEFORE TRUNCATE ON public.supplier_code_counters
        FOR EACH STATEMENT EXECUTE FUNCTION public.protect_supplier_code_counter()
    """)
    op.execute("ALTER TABLE public.supplier_code_counters ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.supplier_code_counters FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY supplier_counter_read ON public.supplier_code_counters FOR SELECT TO CURRENT_USER USING ({TENANT})")
    op.execute(f"CREATE POLICY supplier_counter_first ON public.supplier_code_counters FOR INSERT TO CURRENT_USER WITH CHECK (({TENANT}) AND last_value=1)")
    op.execute(f"CREATE POLICY supplier_counter_next ON public.supplier_code_counters FOR UPDATE TO CURRENT_USER USING ({TENANT}) WITH CHECK ({TENANT})")
    op.execute("REVOKE ALL ON public.supplier_code_counters FROM PUBLIC")
    for function in ("allocate_supplier_code", "protect_supplier_code", "protect_supplier_code_counter"):
        op.execute(f"REVOKE ALL ON FUNCTION public.{function}() FROM PUBLIC")
    op.execute("""
        DO $$ DECLARE r text; BEGIN
            FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role','smb_pos_m0_runtime','m0_runtime'] LOOP
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
                    EXECUTE format('REVOKE ALL ON public.supplier_code_counters FROM %I',r);
                    EXECUTE format('REVOKE ALL ON FUNCTION public.allocate_supplier_code(), public.protect_supplier_code(), public.protect_supplier_code_counter() FROM %I',r);
                    -- Check effective ACLs too: inherited/default privileges
                    -- must not silently preserve a direct counter capability.
                    IF has_table_privilege(r,'public.supplier_code_counters','SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
                       OR has_any_column_privilege(r,'public.supplier_code_counters','SELECT,INSERT,UPDATE,REFERENCES')
                       OR has_function_privilege(r,'public.allocate_supplier_code()','EXECUTE') THEN
                        RAISE EXCEPTION 'Direct supplier counter capability remains after revocation';
                    END IF;
                END IF;
            END LOOP;
        END $$
    """)
    # PostgreSQL checks function EXECUTE when CREATE TRIGGER is performed by
    # the owner. Runtime INSERT invokes the already-installed trigger without
    # granting runtime a callable function or any counter table privileges.


def downgrade():
    raise RuntimeError("Permanent supplier codes require reviewed additive forward recovery")
