"""Guarded runtime SELECT plans. Output contains only counts, node types and times."""
import argparse

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scale", action="store_true", help="Require the scale fixture tenant and synthetic actor")
    args = parser.parse_args()
    raw = load_test_settings()["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8}, hide_parameters=True)
    actor, _, business, _ = ACCOUNTS[0]
    if args.scale:
        from tests.m1.m1_scale_fixture import identifier
        actor, business = identifier(0, "employee"), identifier(0, "business")
    queries = {
        "catalog_page": "SELECT id,name FROM products WHERE business_id=:b ORDER BY name,id LIMIT 25",
        "barcode": "SELECT id FROM products WHERE business_id=:b AND barcode=:barcode",
        "customer_search": "SELECT id FROM customers WHERE business_id=:b AND name ILIKE '%synthetic%' ORDER BY name,id LIMIT 25",
        "inventory_ledger": "SELECT product_id,sum(quantity) FROM inventory_movements WHERE business_id=:b GROUP BY product_id",
        "order_history": "SELECT id FROM orders WHERE business_id=:b ORDER BY created_at DESC LIMIT 25",
    }
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            conn.exec_driver_sql("SET LOCAL statement_timeout='5s'")
            conn.execute(text("SELECT set_config('app.actor_id',:a,true)"), {"a": str(actor)})
            actual = conn.execute(text("SELECT business_id FROM profiles WHERE id=:a AND status='active'"), {"a": actor}).scalar_one()
            if actual != business:
                raise ValueError("Fixture mismatch")
            conn.execute(text("SELECT set_config('app.business_id',:b,true)"), {"b": str(actual)})
            for name, sql in queries.items():
                plan = conn.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql), {"b": actual, "barcode": "SCALE-0-1499" if args.scale else "SYNTHETIC-PROBE"}).scalar_one()[0]
                nodes = [plan["Plan"]]
                for node in nodes:
                    nodes.extend(node.get("Plans", []))
                print(name, plan["Execution Time"], "ms", plan["Plan"]["Actual Rows"], "rows",
                      [node["Node Type"] for node in nodes])
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"BLOCKED: {type(exc).__name__}") from None
