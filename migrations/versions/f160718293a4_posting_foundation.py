"""Durable checkout result and transactional sale invoice counter.

Cutover requires paused legacy writers. Restore/recovery is forward reviewed.
"""
from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision = "f160718293a4"
down_revision = "e05f60718293"
branch_labels = None
depends_on = None

ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"


def upgrade():
    # Fail if historical invoices or protected grants would be filtered. This
    # setting raises for RLS-filtered access; it does not grant an RLS bypass.
    op.execute("SET LOCAL row_security = off")
    # Lock before inspecting numbers or grants, including on an empty installation.
    op.execute("LOCK TABLE public.businesses, public.invoices, public.roles, public.permissions, public.role_permissions IN SHARE ROW EXCLUSIVE MODE")
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM public.role_permissions rp
            JOIN public.permissions p ON p.id=rp.permission_id
            JOIN public.roles r ON r.id=rp.role_id AND r.business_id=rp.business_id
            WHERE p.name='pos.checkout' AND NOT r.is_owner) THEN
            RAISE EXCEPTION 'Existing non-Owner checkout grant requires review';
        END IF;
        IF EXISTS (
            SELECT 1 FROM public.invoices i JOIN public.businesses b ON b.id=i.business_id
            WHERE i.invoice_number !~ '^.+-[0-9]{6,19}$'
               OR regexp_replace(i.invoice_number, '-[0-9]+$', '') <>
                    COALESCE(NULLIF(rtrim(upper(btrim(b.invoice_prefix)), '-'), ''), 'INV')
        ) THEN RAISE EXCEPTION 'Historical invoice prefix or suffix requires mapping'; END IF;
        IF EXISTS (SELECT 1 FROM public.invoices
            WHERE substring(invoice_number from '[0-9]+$')::numeric
                    NOT BETWEEN 1 AND 9223372036854775806
               OR substring(invoice_number from '[0-9]+$') <>
                  lpad(substring(invoice_number from '[0-9]+$')::numeric::text,
                    greatest(6, length(substring(invoice_number from '[0-9]+$')::numeric::text)), '0'))
        THEN RAISE EXCEPTION 'Ambiguous or exhausted historical invoice number'; END IF;
    END $$""")
    op.create_table("invoice_counters",
        sa.Column("business_id", sa.Uuid(), sa.ForeignKey("businesses.id"), primary_key=True),
        sa.Column("document_type", sa.String(64), primary_key=True),
        sa.Column("period", sa.String(32), primary_key=True),
        sa.Column("last_value", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("last_value >= 0"))
    op.execute("""INSERT INTO public.invoice_counters(business_id,document_type,period,last_value)
        SELECT business_id,'sale_invoice','continuous',max(substring(invoice_number from '[0-9]+$')::bigint)
        FROM public.invoices GROUP BY business_id""")
    op.create_table("posting_requests",
        sa.Column("business_id", sa.Uuid(), primary_key=True),
        sa.Column("operation", sa.String(64), primary_key=True),
        sa.Column("request_key", sa.Uuid(), primary_key=True),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("order_id", sa.Uuid()), sa.Column("result", JSONB(none_as_null=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["business_id","actor_id"], ["profiles.business_id","profiles.id"]),
        sa.ForeignKeyConstraint(["business_id","order_id"], ["orders.business_id","orders.id"]),
        sa.UniqueConstraint("business_id","operation","order_id"),
        sa.CheckConstraint("(order_id IS NULL) = (result IS NULL)"))

    for table in ("posting_requests", "invoice_counters"):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC")
    actor_row = f"business_id={TENANT} AND actor_id={ACTOR}"
    op.execute(f"CREATE POLICY posting_read ON public.posting_requests FOR SELECT USING ({actor_row})")
    op.execute(f"CREATE POLICY posting_reserve ON public.posting_requests FOR INSERT WITH CHECK ({actor_row} AND order_id IS NULL)")
    op.execute(f"CREATE POLICY posting_finish ON public.posting_requests FOR UPDATE USING ({actor_row} AND order_id IS NULL) WITH CHECK ({actor_row} AND order_id IS NOT NULL)")
    tenant_row = f"business_id={TENANT} AND {ACTOR} IS NOT NULL"
    op.execute(f"CREATE POLICY counter_read ON public.invoice_counters FOR SELECT USING ({tenant_row})")
    op.execute(f"CREATE POLICY counter_first ON public.invoice_counters FOR INSERT WITH CHECK ({tenant_row} AND last_value=1)")
    op.execute(f"CREATE POLICY counter_next ON public.invoice_counters FOR UPDATE USING ({tenant_row}) WITH CHECK ({tenant_row})")
    op.execute("""CREATE FUNCTION public.increment_only_invoice_counter() RETURNS trigger
        LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.last_value <> OLD.last_value+1 THEN RAISE EXCEPTION 'Invalid invoice counter advance'; END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER counter_increment_only BEFORE UPDATE ON public.invoice_counters
        FOR EACH ROW EXECUTE FUNCTION public.increment_only_invoice_counter()""")
    op.execute("""DO $$ DECLARE r text; BEGIN
        FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role','smb_pos_m0_runtime','m0_runtime'] LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
                EXECUTE format('REVOKE ALL ON public.posting_requests,public.invoice_counters FROM %I',r);
                IF r IN ('smb_pos_m0_runtime','m0_runtime') THEN
                    EXECUTE format('GRANT SELECT, INSERT (business_id,operation,request_key,actor_id,fingerprint), UPDATE (order_id,result) ON public.posting_requests TO %I',r);
                    EXECUTE format('GRANT SELECT, INSERT, UPDATE (last_value) ON public.invoice_counters TO %I',r);
                END IF;
            END IF;
        END LOOP;
    END $$""")
    permission_id = uuid5(UUID("4522fc90-9d94-4818-98a6-f45facf76b0e"), "pos.checkout")
    op.execute(sa.text("""INSERT INTO public.permissions(id,name) VALUES (:id,'pos.checkout')
        ON CONFLICT(name) DO NOTHING""").bindparams(id=permission_id))
    op.execute("""INSERT INTO public.role_permissions(business_id,role_id,permission_id)
        SELECT r.business_id,r.id,p.id FROM public.roles r CROSS JOIN public.permissions p
        WHERE r.is_owner AND p.name='pos.checkout' ON CONFLICT DO NOTHING""")


def downgrade():
    raise RuntimeError("Financial posting downgrade requires reviewed forward recovery")
