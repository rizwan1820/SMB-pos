"""Owner-run PostgreSQL integration checks; writes retained synthetic products.

Requires the approved first-gap migration and the guarded local benchmark.
Never reads .env, contacts Auth, applies migrations, deletes products or resets
counters. Run only while other benchmark writers are paused.
"""
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from getpass import getpass
from math import ceil
from statistics import median
from threading import Event
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from app.database.local_benchmark_guard import RUNTIME, verify_local_connection


def main():
    for key in ("DATABASE_URL", "M0_TEST_MODE", "M0_RUNNER_TEST_MODE"):
        os.environ.pop(key, None)
    os.environ["LOCAL_BENCHMARK_MODE"] = "1"
    url = URL.create("postgresql+psycopg", username=RUNTIME,
                     password=getpass("Guarded local runtime password: "), host="127.0.0.1",
                     port=55433, database="smb_pos_local_benchmark")
    raw = url.render_as_string(hide_password=False)
    verify_local_connection(raw, RUNTIME)
    os.environ["LOCAL_BENCHMARK_RUNTIME_URL"] = raw
    from app.auth.actor import resolve_actor
    from app.database.tenant_context import bind_verified_actor, tenant_session
    from app.models.category import Category
    from app.models.product import Product
    from app.models.product_sku_counter import ProductSkuCounter
    from app.models.supplier import Supplier
    from app.schemas.product import ProductCreate, ProductUpdate
    from app.services import product_service
    from tests.m1.link_test_profiles import ACCOUNTS

    engine = create_engine(url, connect_args={"sslmode": "disable", "connect_timeout": 5}, pool_size=10)
    try:
        with engine.connect() as conn:
            guard = conn.execute(text("SELECT pg_get_functiondef('public.increment_only_product_sku()'::regprocedure)")).scalar_one()
            if "first_available" not in guard:
                raise RuntimeError("STOP: reviewed first-gap migration must be approved and applied first")
            tables = conn.execute(text("SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE oid IN ('public.products'::regclass, 'public.product_sku_counters'::regclass)")).all()
            assert {row[0]: (row[1], row[2]) for row in tables} == {"products": (True, False), "product_sku_counters": (True, True)}, "Unexpected local RLS configuration"
            assert conn.scalar(text("SELECT indisunique FROM pg_index WHERE indexrelid='public.uq_products_business_normalized_sku'::regclass")), "Normalized uniqueness index required"
            assert conn.scalar(text("SELECT count(*) FROM public.product_sku_counters")) == 0, "Missing context exposed counters"
        actors, categories = [], []
        factory = sessionmaker(engine, expire_on_commit=False)
        def scoped(actor):
            return tenant_session(actor, factory)
        for profile_id, _, business_id, _ in ACCOUNTS:
            with Session(engine) as db:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, str(profile_id))
                assert actor.business_id == business_id, "Synthetic actor mismatch"
            with scoped(actor) as db:
                product_service.authorize_product_mutation(db, actor, "products.create")
                categories.append(db.scalar(select(Category.id).where(Category.business_id == business_id).order_by(Category.id).limit(1)))
                assert categories[-1], "Synthetic category required"
            actors.append(actor)
        actor = actors[0]
        prefix = "REV002-" + uuid4().hex[:12]
        counts = Counter()
        for name in ("checkout", "checkin", "before_cursor_execute"):
            event.listen(engine, name, lambda *args, key=name: counts.update([key]))

        def payload(sku=None, tenant=0):
            return ProductCreate(category_id=categories[tenant], name=prefix, sku=sku,
                                 barcode=prefix + uuid4().hex, cost_price="1", selling_price="2",
                                 tax_rate="0", low_stock_threshold=0)
        def counter():
            with scoped(actor) as db:
                return db.scalar(select(ProductSkuCounter.last_value).where(ProductSkuCounter.business_id == actor.business_id)) or 0
        def create(sku=None, tenant=0):
            return product_service.create_product(payload(sku, tenant), actors[tenant])

        with patch.object(product_service, "tenant_session", scoped):
            first = create()
            assert first.sku.startswith("SKU-")
            manual = create(prefix + "-manual")
            assert manual.sku == prefix + "-manual"
            # Reserve a contiguous block, plus a distant BIGINT-boundary SKU.
            start = counter()
            assert start < 9223372036854775600, "Existing counter needs approved seed reconciliation"
            for number in list(range(start + 1, start + 151)) + [9223372036854775807]:
                sku = f"SKU-{number:06d}"
                with scoped(actor) as db:
                    exists = db.scalar(select(Product.id).where(Product.business_id == actor.business_id, func.lower(func.btrim(Product.sku)) == sku.lower()))
                if not exists:
                    create(sku)
            recovered = create()
            assert recovered.sku == f"SKU-{start + 151:06d}", "Recovery skipped an available SKU"
            assert create().sku == f"SKU-{start + 152:06d}"
            product_service.archive_product(manual.id, actor)
            with scoped(actor) as db:
                supplier = Supplier(id=uuid4(), business_id=actor.business_id, name=prefix,
                                    contact_person="Synthetic", phone="", email="", address="")
                db.add(supplier)
                db.commit()
                supplier_id = supplier.id
            link = product_service.assign_supplier_to_product(first.id, supplier_id, actor)
            assert link.product_id == first.id and link.supplier_id == supplier_id
            denied_actor = replace(actor, role_id=uuid4())
            stale_actor = replace(actor, session_epoch=actor.session_epoch - 1)
            for unauthorized in (denied_actor, stale_actor):
                for action in (
                    lambda: product_service.archive_product(first.id, unauthorized),
                    lambda: product_service.assign_supplier_to_product(first.id, supplier_id, unauthorized),
                ):
                    try:
                        action()
                        raise AssertionError("Unauthorized catalog mutation accepted")
                    except HTTPException as error:
                        assert error.status_code == 403
            for sku in (manual.sku, "  " + manual.sku.lower() + "  "):
                try:
                    create(sku)
                    raise AssertionError("Duplicate or archived SKU accepted")
                except HTTPException as error:
                    assert error.status_code == 409
            other = create(manual.sku, tenant=1)
            assert other.business_id != manual.business_id
            with scoped(actor) as db:
                assert db.scalar(select(Product.id).where(Product.id == other.id)) is None
                from sqlalchemy.exc import DBAPIError
                for statement, values in (
                    ("INSERT INTO public.product_sku_counters(business_id,last_value) VALUES (:business,1)", {"business": actors[1].business_id}),
                    ("UPDATE public.product_sku_counters SET last_value=last_value+1000000 WHERE business_id=:business", {"business": actor.business_id}),
                ):
                    try:
                        with db.begin_nested():
                            db.execute(text(statement), values)
                        raise AssertionError("Counter isolation/forward-gap guard accepted invalid write")
                    except DBAPIError as error:
                        assert error.orig.sqlstate in {"42501", "P0001"}
            # Same category ID must fail under a different tenant.
            try:
                product_service.create_product(payload(), actors[1])
                raise AssertionError("Foreign category accepted")
            except HTTPException as error:
                assert error.status_code == 404
            try:
                product_service.create_product(payload(), replace(actor, role_id=uuid4()))
                raise AssertionError("Unauthorized mutation accepted")
            except HTTPException as error:
                assert error.status_code == 403
            before = counter()
            broken = payload().model_copy(update={"barcode": None})
            try:
                product_service.create_product(broken, actor)
                raise AssertionError("Database constraint failure expected")
            except HTTPException as error:
                assert error.status_code == 400
            assert counter() == before, "Failed creation consumed a counter"

            with ThreadPoolExecutor(max_workers=10) as pool:
                concurrent = list(pool.map(lambda _: create(), range(10)))
            assert len({row.sku for row in concurrent}) == 10
            assert len({row.id for row in concurrent}) == 10

            allocated, resume = Event(), Event()
            original = product_service.next_product_sku
            candidate = []
            def intercept(db, business):
                sku = original(db, business)
                candidate.append(sku); allocated.set()
                if not resume.wait(15):
                    raise RuntimeError("Concurrent manual writer timed out")
                return sku
            with patch.object(product_service, "next_product_sku", intercept), ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(create)
                try:
                    assert allocated.wait(15), "Automatic allocation timed out"
                    raced_manual = create(candidate[0])
                finally:
                    resume.set()
                raced_auto = future.result(timeout=20)
                assert raced_auto.sku != raced_manual.sku

            for kind in ("manual", "automatic"):
                cold, warm = [], []
                counts.clear()
                for index in range(35):
                    if index < 5:
                        engine.dispose()
                    started = perf_counter()
                    create(prefix + uuid4().hex if kind == "manual" else None)
                    (cold if index < 5 else warm).append((perf_counter() - started) * 1000)
                ordered = sorted(warm)
                print(f"{kind}: cold median={median(cold):.2f}ms; warm p50={median(warm):.2f}ms p95={ordered[ceil(.95 * len(ordered))-1]:.2f}ms; 35 operations counts={dict(counts)}")
            print("PASS: PostgreSQL product creation, >100 collisions, BIGINT manual SKU, concurrent full creates/manual race, duplicate/archive reservation, rollback, tenant and permission denial")
            print("Synthetic products/supplier retained; no counters reset, no existing SKUs changed.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
