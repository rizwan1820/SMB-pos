"""REV-005 supplier master foundation."""

from uuid import UUID, uuid5

from alembic import op
import sqlalchemy as sa

revision = "12b38fec0ced"
down_revision = "1b2c3d4e5f60"
branch_labels = None
depends_on = None

ACTOR = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
TENANT = "NULLIF(current_setting('app.business_id', true), '')::uuid"
TENANT_ROW = f"({ACTOR} IS NOT NULL AND business_id = {TENANT})"


NAMESPACE = UUID("4522fc90-9d94-4818-98a6-f45facf76b0e")
PERMISSIONS = (
    "suppliers.read",
    "suppliers.create",
    "suppliers.update",
    "suppliers.archive",
    "suppliers.category.manage",
)


def upgrade():
    op.execute("SET LOCAL row_security = off")

    op.execute("""
        LOCK TABLE public.businesses, public.suppliers,
            public.roles, public.permissions,
            public.role_permissions
        IN SHARE ROW EXCLUSIVE MODE
    """)

    op.create_table(
        "supplier_categories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "business_id", sa.Uuid(),
            sa.ForeignKey("businesses.id"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "status", sa.String(50),
            nullable=False, server_default="active",
        ),
        sa.Column(
            "version", sa.Integer(),
            nullable=False, server_default="1",
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            nullable=False, server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True),
            nullable=False, server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "business_id", "id",
            name="uq_supplier_categories_business_id",
        ),
        sa.CheckConstraint(
            "name !~ '^[[:space:]]*$'",
            name="ck_supplier_categories_name_nonblank",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'archived')",
            name="ck_supplier_categories_status",
        ),
        sa.CheckConstraint(
            "version >= 1",
            name="ck_supplier_categories_version",
        ),
    )

    op.create_index(
        "uq_supplier_categories_business_name",
        "supplier_categories",
        ["business_id", sa.text("lower(btrim(name))")],
        unique=True,
        schema="public",
    )

    op.execute(
        "ALTER TABLE public.supplier_categories "
        "ENABLE ROW LEVEL SECURITY"
    )

    op.execute(
        "CREATE POLICY supplier_categories_tenant_read "
        "ON public.supplier_categories "
        f"FOR SELECT USING ({TENANT_ROW})"
    )

    op.execute(
        "CREATE POLICY supplier_categories_tenant_insert "
        "ON public.supplier_categories "
        f"FOR INSERT WITH CHECK ({TENANT_ROW})"
    )

    op.execute(
        "CREATE POLICY supplier_categories_tenant_update "
        "ON public.supplier_categories FOR UPDATE "
        f"USING ({TENANT_ROW}) WITH CHECK ({TENANT_ROW})"
    )

    op.execute(
        "REVOKE ALL ON public.supplier_categories FROM PUBLIC"
    )

    for column, length in (
        ("contact_person", 255),
        ("phone", 50),
        ("email", 255),
        ("address", 500),
    ):
        op.alter_column(
            "suppliers", column,
            existing_type=sa.String(length),
            nullable=True,
        )

    op.add_column(
        "suppliers",
        sa.Column("category_id", sa.Uuid(), nullable=True),
    )

    op.add_column(
        "suppliers",
        sa.Column(
            "version", sa.Integer(),
            nullable=False, server_default="1",
        ),
    )

    op.add_column("suppliers", sa.Column("alternative_phone", sa.String(50), nullable=True))
    op.add_column("suppliers", sa.Column("cnic", sa.String(50), nullable=True))
    op.add_column("suppliers", sa.Column("ntn", sa.String(50), nullable=True))
    op.add_column("suppliers", sa.Column("strn", sa.String(50), nullable=True))
    op.add_column("suppliers", sa.Column("city", sa.String(100), nullable=True))
    op.add_column("suppliers", sa.Column("province", sa.String(100), nullable=True))
    op.add_column("suppliers", sa.Column("country", sa.String(100), nullable=True))
    op.add_column("suppliers", sa.Column("postcode", sa.String(30), nullable=True))
    op.add_column("suppliers", sa.Column("tax_registration_status", sa.String(50), nullable=True))
    op.add_column("suppliers", sa.Column("payment_terms", sa.String(255), nullable=True))

    op.create_check_constraint(
        "ck_suppliers_version",
        "suppliers",
        "version >= 1",
    )

    op.create_foreign_key(
        "fk_suppliers_tenant_category",
        "suppliers", "supplier_categories",
        ["business_id", "category_id"],
        ["business_id", "id"],
    )

    op.create_index(
        "ix_suppliers_business_category",
        "suppliers",
        ["business_id", "category_id", "name", "id"],
    )

    op.create_index(
        "ix_suppliers_business_status_name",
        "suppliers",
        ["business_id", "status", "name", "id"],
    )

    op.execute("""
        DO $$ DECLARE r text; BEGIN
            FOREACH r IN ARRAY ARRAY[
                'anon', 'authenticated', 'service_role',
                'smb_pos_m0_runtime', 'm0_runtime'
            ] LOOP
                IF EXISTS (
                    SELECT 1 FROM pg_roles WHERE rolname=r
                ) THEN
                    EXECUTE format(
                        'REVOKE ALL ON public.supplier_categories FROM %I', r
                    );

                    IF r IN (
                        'smb_pos_m0_runtime', 'm0_runtime'
                    ) THEN
                        EXECUTE format(
                            'GRANT SELECT, INSERT
                             ON public.supplier_categories TO %I', r
                        );

                        EXECUTE format(
                            'GRANT UPDATE (name,status,version,updated_at)
                             ON public.supplier_categories TO %I', r
                        );

                        EXECUTE format(
                            'GRANT UPDATE (category_id,version,alternative_phone,cnic,ntn,strn,city,province,country,postcode,tax_registration_status,payment_terms)
                             ON public.suppliers TO %I', r
                        );
                    END IF;
                END IF;
            END LOOP;
        END $$
    """)




    op.execute("""
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1
                FROM public.role_permissions rp
                JOIN public.permissions p
                    ON p.id = rp.permission_id
                JOIN public.roles r
                    ON r.id = rp.role_id
                    AND r.business_id = rp.business_id
                WHERE NOT r.is_owner
                    AND p.name IN ('suppliers.read', 'suppliers.create', 'suppliers.update', 'suppliers.archive', 'suppliers.category.manage')
            ) THEN
                RAISE EXCEPTION
                    'Existing supplier permission grants require review';
            END IF;
        END $$
    """)

    for name in PERMISSIONS:
        op.execute(sa.text("""
            INSERT INTO public.permissions (id, name)
            VALUES (:id, :name)
            ON CONFLICT (name) DO NOTHING
        """).bindparams(
            id=uuid5(NAMESPACE, name),
            name=name,
        ))

    op.execute("""
        INSERT INTO public.role_permissions
            (business_id, role_id, permission_id)
        SELECT r.business_id, r.id, p.id
        FROM public.roles r
        CROSS JOIN public.permissions p
        WHERE r.is_owner
            AND p.name IN ('suppliers.read', 'suppliers.create', 'suppliers.update', 'suppliers.archive', 'suppliers.category.manage')
        ON CONFLICT DO NOTHING
    """)


def downgrade():
    raise RuntimeError(
        "Supplier master downgrade requires reviewed "
        "restore or forward recovery"
    )
