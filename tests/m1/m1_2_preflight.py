"""Read-only data and relationship gate for the guarded M1.2 migration."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
from tests.m1.m1_guarded_security_migrate import NEW_HEAD


RELATIONS = (
    ("profiles", "role_id", "roles"), ("products", "category_id", "categories"),
    ("orders", "customer_id", "customers"), ("orders", "created_by", "profiles"),
    ("payments", "order_id", "orders"), ("invoices", "order_id", "orders"),
    ("inventory_movements", "product_id", "products"),
    ("inventory_movements", "stock_receipt_id", "stock_receipts"),
    ("inventory_movements", "created_by", "profiles"),
    ("stock_receipts", "supplier_id", "suppliers"),
    ("stock_receipts", "created_by", "profiles"),
    ("returns", "order_id", "orders"), ("returns", "customer_id", "customers"),
    ("returns", "created_by", "profiles"),
    ("refunds", "return_id", "returns"), ("refunds", "order_id", "orders"),
)

INDIRECT_CONFLICTS = (
    ("product_suppliers", "products p ON c.product_id=p.id JOIN public.suppliers s ON c.supplier_id=s.id", "p.business_id <> s.business_id"),
    ("order_items", "orders p ON c.order_id=p.id JOIN public.products s ON c.product_id=s.id", "p.business_id <> s.business_id"),
    ("stock_receipt_items", "stock_receipts p ON c.stock_receipt_id=p.id JOIN public.products s ON c.product_id=s.id", "p.business_id <> s.business_id"),
    ("return_items", "returns p ON c.return_id=p.id JOIN public.products s ON c.product_id=s.id", "p.business_id <> s.business_id"),
    ("return_items", "returns p ON c.return_id=p.id JOIN public.order_items oi ON c.order_item_id=oi.id JOIN public.orders s ON oi.order_id=s.id", "p.business_id <> s.business_id"),
    ("inventory_movements", "stock_receipt_items i ON c.stock_receipt_item_id=i.id JOIN public.stock_receipts p ON i.stock_receipt_id=p.id", "c.business_id <> p.business_id"),
)


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    verify_connection(settings["M0_TEST_RUNTIME_DATABASE_URL"], "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != NEW_HEAD:
                raise M0GuardError("Guarded target is not at reviewed M1.1 head")
            for child, key, parent in RELATIONS:
                count = conn.execute(text(f"SELECT count(*) FROM public.{child} c JOIN public.{parent} p ON c.{key}=p.id WHERE c.business_id <> p.business_id")).scalar_one()
                if count:
                    raise M0GuardError(f"Conflicting tenant relationship: {child}.{key}: {count}")
            for child, joins, mismatch in INDIRECT_CONFLICTS:
                count = conn.execute(text(f"SELECT count(*) FROM public.{child} c JOIN public.{joins} WHERE {mismatch}")).scalar_one()
                if count:
                    raise M0GuardError(f"Conflicting indirect tenant relationship: {child}: {count}")
            names = conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")).scalars().all()
            if len(names) != 23:
                raise M0GuardError("Unexpected public table inventory")
            for name in names:
                count = conn.execute(text(f'SELECT count(*) FROM public."{name}"')).scalar_one()
                print(f"ROWS {name}: {count}")
            conn.rollback()
    finally:
        engine.dispose()
    print(f"PASS: guarded {NEW_HEAD}; {len(RELATIONS)} direct and {len(INDIRECT_CONFLICTS)} indirect tenant relationships have no conflicts")


if __name__ == "__main__":
    main()
