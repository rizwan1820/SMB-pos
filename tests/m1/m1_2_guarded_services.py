"""Read-only ordinary service regression under guarded non-owner RLS."""

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    os.environ["DATABASE_URL"] = raw
    os.environ["SUPABASE_URL"] = PROJECT_URL
    os.environ["SUPABASE_KEY"] = "synthetic-test-only"
    from app.auth.actor import resolve_actor
    from app.database.tenant_context import bind_verified_actor
    from app.schemas.report import ReportRange
    from app.services import (
        business_service, category_service, customer_service, inventory_service,
        invoice_service, order_service, product_service, report_service,
        return_service, role_service, stock_receipt_service, supplier_service,
        user_service,
    )

    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        for profile_id, _, business_id, _ in ACCOUNTS:
            with Session(engine) as db:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, profile_id)
                db.rollback()
            if actor.business_id != business_id:
                raise RuntimeError("Actor business mismatch")
            if business_service.get_business_settings(actor)["id"] != str(business_id):
                raise RuntimeError("Business settings read failed")
            if len(role_service.get_roles_for_business(actor)) != 1:
                raise RuntimeError("Role list read failed")
            if len(user_service.get_users(actor)) != 2:
                raise RuntimeError("User list read failed")
            customers = customer_service.get_customers_for_business(actor)
            if len(customers) != 1 or customers[0].business_id != business_id:
                raise RuntimeError("Customer list tenant scope failed")
            for name, result in (
                ("categories", category_service.get_categories_for_business(actor)),
                ("suppliers", supplier_service.get_suppliers_for_business(actor)),
                ("products", product_service.get_products_for_business(actor)),
                ("orders", order_service.get_orders(actor)),
                ("returns", return_service.get_returns(actor)),
                ("invoices", invoice_service.get_invoices(actor)),
                ("receipts", stock_receipt_service.get_stock_receipts(actor)),
                ("low_stock", inventory_service.get_low_stock_products(actor)),
            ):
                if result:
                    raise RuntimeError(f"Unexpected guarded {name} fixture")
            dashboard = report_service.get_dashboard(ReportRange.today, None, None, actor)
            if dashboard["order_count"] != 0:
                raise RuntimeError("Dashboard tenant scope failed")
        print("PASS: guarded non-owner two-tenant ordinary service reads, lists and dashboard under RLS")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
