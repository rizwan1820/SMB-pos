"""Offline manifest by default; apply only to an approved, backed-up SMB-POS-TEST window."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import islice
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import create_engine, insert, select, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from app.models.business import Business
from app.models.category import Category
from app.models.customer import Customer
from app.models.inventory_movement import InventoryMovement
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.models.product import Product
from app.models.profile import Profile
from app.models.role import Role

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
PRICE = Decimal("12.50")


def identifier(tenant, kind, n=0):
    return uuid5(NAMESPACE_URL, f"smb-pos-test/scale-v1/{tenant}/{kind}/{n}")


def batches(rows):
    rows = iter(rows)
    while batch := list(islice(rows, 500)):
        yield batch


def generate(t):
    """Synthetic historical cash sales. Deterministic UUIDs; no provider identities."""
    def uid(kind, n=0):
        return identifier(t, kind, n)
    b, r, cat = uid("business"), uid("role"), uid("category")
    yield Business, [dict(id=b, name=f"Synthetic Scale {t}", status="active", currency="PKR", invoice_prefix="INV", seat_cap=5)]
    yield Role, [dict(id=r, business_id=b, name="Synthetic benchmark employee", is_owner=False)]
    yield Profile, (dict(id=uid("employee", n), business_id=b, role_id=r, name=f"Fixture employee {n}") for n in range(5))
    yield Category, [dict(id=cat, business_id=b, name="Synthetic benchmark")]
    yield Product, (dict(id=uid("product", n), business_id=b, category_id=cat, name=f"Product {n:04}",
                         barcode=f"SCALE-{t}-{n:04}", sku=f"SCALE-{t}-{n:04}", cost_price=Decimal("8.25"),
                         selling_price=PRICE, tax_rate=Decimal(0)) for n in range(1500))
    yield Customer, (dict(id=uid("customer", n), business_id=b, name=f"Synthetic customer {n:04}") for n in range(1000))
    yield InventoryMovement, (dict(id=uid("opening", n), business_id=b, product_id=uid("product", n),
                                  movement_type="opening", quantity=100, reference="scale-v1",
                                  created_by=uid("employee"), created_at=START) for n in range(1500))
    # Keep parents before children; memory is bounded by this transaction batch.
    for start in range(0, 10000, 100):
        orders, lines, sales, invoices, payments = [], [], [], [], []
        for n in range(start, start + 100):
            order = uid("order", n)
            actor = uid("employee", n % 5)
            stamp = START + timedelta(minutes=1 + n * 10)
            size = 5 if n < 8500 else 4
            total = PRICE * size
            orders.append(dict(id=order, business_id=b, customer_id=uid("customer", n % 1000),
                               subtotal=total, total_amount=total, created_by=actor, created_at=stamp))
            invoices.append(dict(id=uid("invoice", n), business_id=b, order_id=order, invoice_number=f"INV-{n+1:06}",
                                 invoice_date=stamp, created_at=stamp))
            payments.append(dict(id=uid("payment", n), business_id=b, order_id=order, method="cash", amount=total, created_at=stamp))
            for j in range(size):
                k = n * 5 + j
                prod = uid("product", k % 1500)
                lines.append(dict(id=uid("line", k), business_id=b, order_id=order, product_id=prod,
                                  quantity=1, unit_price=PRICE, line_total=PRICE))
                sales.append(dict(id=uid("sale", k), business_id=b, product_id=prod, movement_type="sale",
                                  quantity=-1, reference=str(order), created_by=actor, created_at=stamp))
        yield Order, orders
        yield OrderItem, lines
        yield Invoice, invoices
        yield Payment, payments
        yield InventoryMovement, sales


def run(consume):
    counts = Counter()
    for t in range(2):
        for model, rows in generate(t):
            for batch in batches(rows):
                consume(model, batch)
                counts[model.__tablename__] += len(batch)
    expected = dict(businesses=2, roles=2, profiles=10, categories=2, products=3000, customers=2000,
                    orders=20000, order_items=97000, invoices=20000, payments=20000, inventory_movements=100000)
    if counts != expected:
        raise RuntimeError("Fixture count mismatch")
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.apply:
        print("Offline manifest", run(lambda model, batch: None))
        return
    raw = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8}, hide_parameters=True)
    try:
        with engine.begin() as conn:
            conn.execute(text("SET LOCAL lock_timeout='3s'"))
            conn.execute(text("SET LOCAL statement_timeout='30s'"))
            if conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one() != "e05f60718293":
                raise RuntimeError("Unreviewed schema revision")
            if conn.execute(select(Business.id).where(Business.id.in_([identifier(t, "business") for t in range(2)]))).first():
                raise RuntimeError("Fixture already exists")
            counts = run(lambda model, batch: conn.execute(insert(model.__table__), batch))
            for t in range(2):
                # Check stored NUMERIC values, document/link cardinality and ledger projection before commit.
                row = conn.execute(text("""
                    WITH lines AS (
                        SELECT order_id, sum(line_total) AS amount FROM order_items
                        WHERE business_id=:b GROUP BY order_id
                    ), sales AS (
                        SELECT reference, -sum(quantity) AS units FROM inventory_movements
                        WHERE business_id=:b AND movement_type='sale' GROUP BY reference
                    )
                    SELECT count(*), sum(o.total_amount),
                           count(*) FILTER (WHERE l.amount IS DISTINCT FROM o.total_amount
                              OR p.amount IS DISTINCT FROM o.total_amount OR i.id IS NULL
                              OR s.units * 12.50 IS DISTINCT FROM o.total_amount)
                    FROM orders o LEFT JOIN lines l ON l.order_id=o.id
                    LEFT JOIN payments p ON p.business_id=o.business_id AND p.order_id=o.id
                    LEFT JOIN invoices i ON i.business_id=o.business_id AND i.order_id=o.id
                    LEFT JOIN sales s ON s.reference=o.id::text WHERE o.business_id=:b
                """), {"b": identifier(t, "business")}).one()
                if tuple(row) != (10000, Decimal("606250.00"), 0):
                    raise RuntimeError("Synthetic financial reconciliation failed")
                stocks = conn.execute(text("""
                    SELECT count(*), min(stock), sum(stock) FROM (
                        SELECT product_id, sum(quantity) AS stock FROM inventory_movements
                        WHERE business_id=:b GROUP BY product_id
                    ) inventory
                """), {"b": identifier(t, "business")}).one()
                if stocks[0] != 1500 or stocks[1] < 0 or stocks[2] != 101500:
                    raise RuntimeError("Synthetic stock reconciliation failed")
        print("Fixture committed", counts)
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"BLOCKED: {type(exc).__name__}; inspect privately") from None
