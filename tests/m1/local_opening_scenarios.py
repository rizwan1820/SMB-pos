"""Actual PostgreSQL C3 scenarios, called only by the guarded owner-run entry point."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from math import ceil
from statistics import median
from threading import Event, local
from time import monotonic, perf_counter, sleep
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import event, func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.actor import resolve_actor
from app.database.tenant_context import bind_verified_actor, tenant_session
from app.models.business import Business
from app.models.profile import Profile
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.permission import Permission
from app.models.product import Product
from app.models.product_sku_counter import ProductSkuCounter
from app.models.inventory_movement import InventoryMovement
from app.models.posting import PostingRequest
from app.models.supplier import Supplier
from app.schemas.inventory import OpeningStockCreate, StockAdjustmentCreate
from app.schemas.product import ProductCreate, ProductUpdate
from app.schemas.order import CheckoutRequest, CheckoutItem, PaymentMethod
from app.schemas.stock_receipt import StockReceiptCreate, StockReceiptItemCreate
from app.schemas.catalogue import CatalogueCreate
from app.schemas.role import RoleUpdate
from app.services import product_service, inventory_service, posting, order_service, stock_receipt_service, catalogue_service, role_service
from app.services.business_time import business_date


GRANTS = {"products.create", "products.update", "inventory.opening.post", "pos.checkout", "roles.manage"}


def seed(migrator, runtime, prefix):
    """New isolated synthetic tenants; existing owners/roles are never modified."""
    identities = []
    with Session(migrator) as db:
        permissions = dict(db.execute(select(Permission.name, Permission.id).where(Permission.name.in_(GRANTS))).all())
        assert set(permissions) == GRANTS, "Required permissions missing"
        for number in range(2):
            business = Business(id=uuid4(), name=f"{prefix}-tenant-{number}", timezone="Asia/Karachi")
            db.add(business)
            db.flush()
            owner = Role(id=uuid4(), name="Owner", business_id=business.id, is_owner=True)
            worker = Role(id=uuid4(), name=prefix + "-worker", business_id=business.id)
            denied = Role(id=uuid4(), name=prefix + "-denied", business_id=business.id)
            db.add_all([owner, worker, denied])
            db.flush()
            ids = []
            for index, role in enumerate((owner, worker, denied)):
                profile = Profile(id=uuid4(), business_id=business.id, role_id=role.id,
                                  name=f"{prefix}-actor-{index}", status="active", session_epoch=1)
                db.add(profile)
                ids.append(profile.id)
                grants = GRANTS if index == 0 else GRANTS - {"roles.manage"} if index == 1 else {"products.create"}
                for name in grants:
                    db.add(RolePermission(business_id=business.id, role_id=role.id, permission_id=permissions[name]))
            db.flush()
            identities.append(ids)
        db.commit()
    actors = []
    for ids in identities:
        group = []
        for identity in ids:
            with Session(runtime) as db:
                bind_verified_actor(db, identity)
                group.append(resolve_actor(db, str(identity)))
        actors.append(group)
    return actors


def serialized(migrator, first, second, hold, wait):
    """Prove the second worker actually blocks on PostgreSQL, then release first."""
    acquired, attempted, release = Event(), Event(), Event()
    thread = local()
    state = {}
    originals = {target: getattr(*target) for target in {hold, wait}}

    def wrapper(target):
        original = originals[target]
        def call(db, *args, **kwargs):
            if getattr(thread, "slot", None) == 1 and target == wait and not attempted.is_set():
                state["pid"] = db.scalar(text("SELECT pg_backend_pid()"))
                attempted.set()
            result = original(db, *args, **kwargs)
            if getattr(thread, "slot", None) == 0 and target == hold and not acquired.is_set():
                acquired.set()
                assert release.wait(8), "First worker release timed out"
            return result
        return call

    def invoke(slot, action):
        thread.slot = slot
        try:
            return ("ok", action())
        except HTTPException as error:
            return ("http", error.status_code)

    with ExitStack() as stack:
        for target in originals:
            stack.enter_context(patch.object(*target, wrapper(target)))
        with ThreadPoolExecutor(max_workers=2) as pool:
            left = pool.submit(invoke, 0, first)
            try:
                assert acquired.wait(6), "First worker did not acquire guard"
                right = pool.submit(invoke, 1, second)
                assert attempted.wait(3), "Second worker did not attempt guard"
                deadline = monotonic() + 3
                blocked = False
                with migrator.connect() as conn:
                    while monotonic() < deadline:
                        blocked = bool(conn.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": state["pid"]}))
                        if blocked:
                            break
                        sleep(0.02)
                assert blocked, "Concurrency test did not observe a database lock wait"
            finally:
                release.set()
            return left.result(timeout=10), right.result(timeout=10)


def run(migrator, runtime, journal=None):
    journal = journal if journal is not None else {}
    prefix = "REV003-" + uuid4().hex[:12]
    journal.update(fixture_prefix=prefix, scenarios=[], performance=[])
    actors = seed(migrator, runtime, prefix)
    owner, employee, denied = actors[0]
    foreign = actors[1][0]
    factory = sessionmaker(runtime, expire_on_commit=False)
    scoped = lambda actor: tenant_session(actor, factory)

    def step(name):
        journal["current_scenario"] = name

    def passed():
        journal["scenarios"].append(journal["current_scenario"])
        print("PASS:", journal["current_scenario"])

    def payload(product_id, **changes):
        data = dict(product_id=product_id, quantity="5.125", opening_unit_cost="0", effective_date=business_date(owner.timezone))
        data.update(changes)
        return OpeningStockCreate(**data)

    def product(actor=owner):
        return product_service.create_product(ProductCreate(name=prefix, cost_price="1", selling_price="2", tax_rate="0"), actor)

    def combined(**changes):
        data = dict(name=prefix, selling_price="2", opening_stock=dict(quantity="5.125", opening_unit_cost="1.25", effective_date=business_date(owner.timezone)))
        data.update(changes)
        return ProductCreate(**data)

    def post(stock, key=None, actor=owner):
        return inventory_service.create_opening_stock(stock, actor, key or uuid4())

    def state(actor=owner):
        with scoped(actor) as db:
            return tuple(db.scalar(select(func.count()).select_from(model).where(model.business_id == actor.business_id))
                         for model in (Product, InventoryMovement, PostingRequest)) + (
                db.scalar(select(ProductSkuCounter.last_value).where(ProductSkuCounter.business_id == actor.business_id)),)

    def movements(product_id, actor=owner):
        with scoped(actor) as db:
            return db.execute(select(InventoryMovement.movement_type, InventoryMovement.quantity,
                                     InventoryMovement.opening_unit_cost, InventoryMovement.effective_date)
                              .where(InventoryMovement.product_id == product_id,
                                     InventoryMovement.business_id == actor.business_id)).all()

    def denied_call(code, action):
        try:
            action()
        except HTTPException as error:
            assert error.status_code == code, "Unexpected denial status"
        else:
            raise AssertionError("Expected denial did not occur")

    modules = (product_service, inventory_service, posting, order_service, stock_receipt_service, catalogue_service, role_service)
    with ExitStack() as stack:
        for module in modules:
            stack.enter_context(patch.object(module, "tenant_session", scoped))
        step("direct SQL snapshots, finite values and zero cost")
        target = product()
        invalid = [("1", None, None), ("1", "0", None), ("1", None, business_date(owner.timezone)),
                   ("0", "0", business_date(owner.timezone)), ("-1", "0", business_date(owner.timezone)),
                   ("1", "-1", business_date(owner.timezone))]
        for value in ("NaN", "Infinity", "-Infinity"):
            invalid.extend([(value, "0", business_date(owner.timezone)), ("1", value, business_date(owner.timezone))])
        for quantity, cost, effective in invalid:
            before = state()
            try:
                with scoped(owner) as db:
                    db.execute(text("""INSERT INTO public.inventory_movements
                        (id,business_id,product_id,movement_type,quantity,opening_unit_cost,effective_date,created_by)
                        VALUES (:id,:b,:p,'opening',CAST(:q AS numeric),CAST(:c AS numeric),:d,:a)"""),
                        dict(id=uuid4(), b=owner.business_id, p=target.id, q=quantity, c=cost, d=effective, a=owner.id))
                    db.commit()
            except DBAPIError as error:
                assert error.orig.sqlstate in {"23514", "22003"}, "Unexpected direct SQL rejection"
                if "NaN" in (quantity, cost):
                    assert error.orig.sqlstate == "23514", "NaN must be rejected by enforcement"
            else:
                raise AssertionError("Invalid direct opening committed")
            assert state() == before, "Rejected SQL changed state"
        result = post(payload(target.id))
        assert Decimal(result["opening_unit_cost"]) == 0
        assert movements(target.id) == [("opening", Decimal("5.125"), Decimal("0.00"), business_date(owner.timezone))]
        passed()

        step("non-opening inserts retain nullable snapshots")
        compatible = product()
        with scoped(owner) as db:
            db.add(InventoryMovement(business_id=owner.business_id, product_id=compatible.id,
                                    movement_type="received", quantity=Decimal("1.125"), created_by=owner.id))
            db.commit()
        assert movements(compatible.id) == [("received", Decimal("1.125"), None, None)]
        passed()

        step("tenant, actor, permission and stale epoch isolation")
        empty = product()
        before = state()
        denied_call(403, lambda: post(payload(empty.id), actor=denied))
        denied_call(403, lambda: post(payload(empty.id), actor=replace(employee, session_epoch=employee.session_epoch + 1)))
        denied_call(404, lambda: post(payload(empty.id), actor=foreign))
        assert state() == before
        assert movements(empty.id, foreign) == []
        key = uuid4()
        post(payload(empty.id), key, employee)
        before = state()
        denied_call(403, lambda: post(payload(empty.id), key, owner))
        assert state() == before
        assert len(movements(empty.id)) == 1
        passed()

        for changed in (False, True):
            step("concurrent changed-payload key" if changed else "concurrent identical key")
            target, key = product(), uuid4()
            stock = payload(target.id)
            left, right = serialized(migrator, lambda: post(stock, key),
                                     lambda: post(payload(target.id, quantity="6") if changed else stock, key),
                                     (posting, "claim_operation"), (posting, "claim_operation"))
            assert left[0] == "ok"
            assert right == ("http", 409) if changed else right == left
            assert len(movements(target.id)) == 1
            with scoped(owner) as db:
                claim = db.get(PostingRequest, (owner.business_id, "opening_stock", key))
                assert claim.result == left[1] and str(claim.opening_movement_id) == left[1]["id"]
            passed()

        step("concurrent different-key openings")
        target = product()
        before = state()
        left, right = serialized(migrator, lambda: post(payload(target.id)), lambda: post(payload(target.id)),
                                 (inventory_service, "lock_products"), (inventory_service, "lock_products"))
        assert left[0] == "ok" and right == ("http", 409)
        assert len(movements(target.id)) == 1
        assert state()[2] == before[2] + 1
        passed()

        # A real supplier receipt uses its existing service and calculations.
        with Session(migrator) as db:
            supplier = Supplier(
                id=uuid4(),
                business_id=owner.business_id,
                name=prefix,
                contact_person="Synthetic Test Contact",
                phone="0000000000",
                email=f"{prefix.lower()}@example.invalid",
                address="Synthetic local verification fixture",
                status="active",
            )
            db.add(supplier)
            db.flush()
            supplier_id = supplier.id
            db.commit()
        for kind in ("checkout", "receipt", "adjustment"):
            for opening_first in (True, False):
                step(f"opening versus {kind}, opening_first={opening_first}")
                target = product()
                stock = payload(target.id)
                if kind == "checkout":
                    module = order_service
                    request = CheckoutRequest(payment_method=PaymentMethod.cash, items=[CheckoutItem(product_id=target.id, quantity="1")])
                    other = lambda: order_service.checkout(request, owner, uuid4())
                elif kind == "receipt":
                    module = stock_receipt_service
                    request = StockReceiptCreate(supplier_id=supplier_id, receipt_date=business_date(owner.timezone), items=[StockReceiptItemCreate(product_id=target.id, quantity="2", unit_cost="1")])
                    other = lambda: stock_receipt_service.create_stock_receipt(request, owner)
                else:
                    module = inventory_service
                    request = StockAdjustmentCreate(product_id=target.id, quantity="2", adjustment_type="adjustment_in")
                    other = lambda: inventory_service.adjust_stock(request, owner)
                opening = lambda: post(stock)
                first, second = (opening, other) if opening_first else (other, opening)
                hold, wait = ((inventory_service, "lock_products"), (module, "lock_products")) if opening_first else ((module, "lock_products"), (inventory_service, "lock_products"))
                left, right = serialized(migrator, first, second, hold, wait)
                rows = movements(target.id)
                if opening_first:
                    assert left[0] == right[0] == "ok"
                    assert len(rows) == 2
                    assert sum(row[1] for row in rows) == (Decimal("4.125") if kind == "checkout" else Decimal("7.125"))
                    if kind == "checkout":
                        assert Decimal(right[1]["total_amount"]) == Decimal("2")
                elif kind == "checkout":
                    assert left == ("http", 400) and right[0] == "ok"
                    assert len(rows) == 1 and rows[0][1] == Decimal("5.125")
                else:
                    assert left[0] == "ok" and right == ("http", 409)
                    assert len(rows) == 1 and rows[0][1] == Decimal("2")
                passed()

        step("automatic SKU contention with complete product posting")
        before = state()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: product_service.create_product(combined(), owner, uuid4()), range(8)))
        assert len({row["product"]["sku"] for row in results}) == 8
        after = state()
        assert after[:3] == tuple(value + 8 for value in before[:3])
        assert after[3] == before[3] + 8
        for row in results:
            assert len(movements(UUID(row["product"]["id"]))) == 1
        passed()

        step("rollback after insertion and immediately before commit")
        original = inventory_service.opening_in_transaction
        def fail_after(*args):
            original(*args)
            raise RuntimeError("Synthetic post-insert failure")
        for before_commit in (False, True):
            before = state()
            def reject_commit(session):
                if not session.in_nested_transaction():
                    raise RuntimeError("Synthetic pre-commit failure")
            with ExitStack() as faults:
                if before_commit:
                    event.listen(Session, "before_commit", reject_commit)
                    faults.callback(event.remove, Session, "before_commit", reject_commit)
                else:
                    faults.enter_context(patch.object(inventory_service, "opening_in_transaction", fail_after))
                try:
                    product_service.create_product(combined(), owner, uuid4())
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("Injected failure did not abort")
            assert state() == before, "Atomic rollback failed"
        passed()

        step("uncertain commit recovery and snapshot replay across business midnight")
        data, key = combined(), uuid4()
        def lost_response(session):
            if not session.in_nested_transaction():
                raise RuntimeError("Synthetic response loss after real commit")
        event.listen(Session, "after_commit", lost_response)
        try:
            try:
                product_service.create_product(data, owner, key)
            except Exception:
                pass
            else:
                raise AssertionError("Post-commit fault was not injected")
        finally:
            event.remove(Session, "after_commit", lost_response)
        with scoped(owner) as db:
            claim = db.get(PostingRequest, (owner.business_id, "product_with_opening", key))
            assert claim is not None and claim.result is not None
            saved = claim.result
        product_service.update_product(UUID(saved["product"]["id"]), ProductUpdate(name=prefix + "-renamed"), owner)
        before = state()
        # Only the clock is injected. PostgreSQL posting/replay remains real.
        with patch("app.services.business_time.business_date", return_value=data.opening_stock.effective_date + timedelta(days=1)):
            replay = product_service.create_product(data, owner, key)
        assert replay == saved and state() == before
        passed()

        step("permission revocation serializes after an in-flight opening")
        target = product()
        worker_grants = GRANTS - {"roles.manage"}
        with scoped(owner) as db:
            worker_name = db.get(Role, employee.role_id).name
        revoke = RoleUpdate(name=worker_name, expected_name=worker_name,
                            expected_permission_names=sorted(worker_grants),
                            permission_names=sorted(worker_grants - {"inventory.opening.post"}))
        left, right = serialized(migrator, lambda: post(payload(target.id), actor=employee),
                                 lambda: role_service.update_role(employee.role_id, revoke, owner),
                                 (product_service, "authorize_product_mutation"), (role_service, "lock_tenant_and_authorize"))
        assert left[0] == right[0] == "ok" and len(movements(target.id)) == 1
        empty = product()
        before = state()
        denied_call(403, lambda: post(payload(empty.id), actor=employee))
        with scoped(owner) as db:
            assert db.get(Profile, employee.id).session_epoch > employee.session_epoch
        assert state() == before and movements(empty.id) == []
        passed()

        step("permission revocation commits before a waiting opening")
        restore = RoleUpdate(name=worker_name, expected_name=worker_name,
                             expected_permission_names=sorted(worker_grants - {"inventory.opening.post"}),
                             permission_names=sorted(worker_grants))
        role_service.update_role(employee.role_id, restore, owner)
        with Session(runtime) as db:
            bind_verified_actor(db, employee.id)
            employee = resolve_actor(db, str(employee.id))
        target = product()
        left, right = serialized(migrator, lambda: role_service.update_role(employee.role_id, revoke, owner),
                                 lambda: post(payload(target.id), actor=employee),
                                 (role_service, "lock_tenant_and_authorize"), (product_service, "authorize_product_mutation"))
        assert left[0] == "ok" and right == ("http", 403)
        assert movements(target.id) == []
        with scoped(owner) as db:
            assert db.get(Profile, employee.id).session_epoch > employee.session_epoch
        passed()

        step("performance measurements")
        performance(runtime, owner, product, combined, payload, post, scoped, prefix, journal["performance"])
    journal["current_scenario"] = "finished"
    return journal


def performance(engine, actor, product, combined, payload, post, scoped, prefix, reports):
    """Service/database timings only. Setup and state assertions are outside samples."""
    counts = Counter()
    listeners = {}
    for name in ("checkout", "before_cursor_execute"):
        def capture(*args, key=name):
            counts[key] += 1
        event.listen(engine, name, capture)
        listeners[name] = capture
    try:
        counts.clear()
        product_service.get_products_for_business(actor, limit=25)
        small_sql = counts["before_cursor_execute"]
        # Representative catalogue size; fixture writes are not timed samples.
        with scoped(actor) as db:
            product_service.authorize_product_mutation(db, actor, "products.create")
            db.add_all([Product(business_id=actor.business_id, name=f"{prefix}-catalogue-{index:04}",
                                sku=f"{prefix}-manual-{index:04}", cost_price=Decimal("1"),
                                selling_price=Decimal("2"), tax_rate=Decimal("0")) for index in range(3000)])
            db.commit()
        counts.clear()
        product_service.get_products_for_business(actor, limit=25)
        assert counts["before_cursor_execute"] == small_sql, "List SQL count grew with catalogue size"
        with scoped(actor) as db:
            fixture_size = db.scalar(select(func.count()).select_from(Product).where(Product.business_id == actor.business_id))
        assert fixture_size >= 3000
        for flow in ("standalone_opening", "product_with_opening", "replay", "ordinary_product", "product_list", "product_search", "attribute_create"):
            samples = {"cold": [], "warm": []}
            for mode, amount in (("cold", 5), ("warm", 30)):
                for _ in range(amount):
                    if flow == "standalone_opening":
                        target = product()
                        action = lambda: post(payload(target.id))
                    elif flow == "product_with_opening":
                        data = combined()
                        action = lambda: product_service.create_product(data, actor, uuid4())
                    elif flow == "replay":
                        data, key = combined(), uuid4()
                        expected = product_service.create_product(data, actor, key)
                        action = lambda: product_service.create_product(data, actor, key)
                    elif flow == "ordinary_product":
                        action = product
                    elif flow in {"product_list", "product_search"}:
                        action = lambda: product_service.get_products_for_business(actor, search=prefix if flow == "product_search" else None, limit=25)
                    else:
                        attribute = CatalogueCreate(name=prefix + "-" + uuid4().hex)
                        action = lambda: catalogue_service.create_attribute("brands", attribute, actor)
                    if mode == "cold":
                        engine.dispose()  # New client connection; not a cold PostgreSQL buffer cache.
                    counts.clear()
                    started = perf_counter()
                    result = action()
                    elapsed = perf_counter() - started
                    samples[mode].append({"seconds": elapsed, "sql": counts["before_cursor_execute"], "checkouts": counts["checkout"]})
                    assert counts["checkout"] == 1, "Service unexpectedly checked out multiple connections"
                    if flow == "replay":
                        assert result == expected
                    elif flow in {"product_list", "product_search"}:
                        assert len(result) <= 25 and all(row.business_id == actor.business_id for row in result)
                    else:
                        assert result is not None
                    # Database assertions occur after the timing/count boundary.
                    with scoped(actor) as db:
                        if flow == "standalone_opening":
                            movement = db.get(InventoryMovement, UUID(result["id"]))
                            assert movement.product_id == target.id and movement.opening_unit_cost == 0
                        elif flow in {"product_with_opening", "replay"}:
                            movement = db.get(InventoryMovement, UUID(result["opening_movement_id"]))
                            assert movement.product_id == UUID(result["product"]["id"])
                            assert db.get(Product, movement.product_id).sku == result["product"]["sku"]
                        elif flow == "ordinary_product":
                            assert db.get(Product, result.id).sku == result.sku
                        elif flow == "attribute_create":
                            assert db.get(catalogue_service.catalogue_model("brands"), result["id"]).name == attribute.name
            limit = (1, 2) if flow in {"product_search", "attribute_create"} else (2, 3)
            summary = {"flow": flow, "scope": "service/database; cold means fresh pool connection", "samples": samples,
                       "catalogue_size_at_start": fixture_size, "list_sql_small_and_large": small_sql}
            for mode, values in samples.items():
                times = sorted(value["seconds"] for value in values)
                summary[mode] = {"median_seconds": median(times), "p95_seconds": times[ceil(len(times) * .95) - 1],
                                 "sql_counts": sorted({value["sql"] for value in values}),
                                 "checkout_counts": sorted({value["checkouts"] for value in values})}
            reports.append(summary)
            assert summary["warm"]["median_seconds"] < limit[0] and summary["warm"]["p95_seconds"] < limit[1], "Warm performance target exceeded"
            print("PASS: performance", flow, summary["warm"])
    finally:
        for name, listener in listeners.items():
            event.remove(engine, name, listener)
    return reports
