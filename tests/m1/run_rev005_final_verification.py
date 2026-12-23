"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    import sys
    import warnings
    import math
    import statistics
    import hashlib
    from pathlib import Path
    from datetime import datetime, timezone
    from uuid import uuid4
    from time import perf_counter
    from threading import Barrier, local
    from concurrent.futures import ThreadPoolExecutor
    from collections import Counter
    from unittest.mock import patch

    from fastapi import HTTPException
    from sqlalchemy import create_engine, text, event
    from sqlalchemy.engine import URL
    from sqlalchemy.orm import Session, sessionmaker

    from app.auth.actor import resolve_actor
    from app.database.tenant_context import (
        bind_verified_actor,
        tenant_session,
    )
    from app.schemas.supplier import (
        SupplierCreate,
        SupplierVersionedUpdate,
        SupplierArchive,
        SupplierReactivate,
    )
    from app.services import supplier_service as suppliers

    DATABASE = "smb_pos_rev005_fresh"
    HEAD = "34e5ab9c7d21"
    ADMIN = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"
    PREFIX = "Synthetic REV005 B2 Verification "

    PERMISSIONS = {
        "suppliers.read",
        "suppliers.create",
        "suppliers.update",
        "suppliers.archive",
        "suppliers.reactivate",
        "suppliers.category.manage",
    }

    REPORT = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-concurrency-performance-verification.txt")

    lines = [
        "REV-005 final concurrency and performance verification",
        datetime.now(timezone.utc).isoformat(),
    ]

    engines = []
    metrics = local()
    phase = "initialization"


    def require(condition, message):
        lines.append(("PASS: " if condition else "FAIL: ") + message)
        if not condition:
            raise RuntimeError(message)


    def engine_for(role, password):
        engine = create_engine(
            URL.create(
                "postgresql+psycopg",
                username=role,
                password=password,
                host="127.0.0.1",
                port=55433,
                database=DATABASE,
            ),
            connect_args={
                "hostaddr": "127.0.0.1",
                "sslmode": "disable",
                "connect_timeout": 5,
                "options": (
                    "-c statement_timeout=20000 "
                    "-c lock_timeout=10000 "
                    "-c row_security=on"
                ),
            },
            pool_size=3,
            max_overflow=0,
            pool_timeout=10,
            hide_parameters=True,
        )
        engines.append(engine)
        return engine


    def verify(conn, role):
        identity = conn.execute(text("""
            SELECT current_database(), current_user,
                   session_user, host(inet_server_addr()),
                   inet_server_port(),
                   current_setting('server_version_num')::integer,
                   rolsuper, rolbypassrls, rolcreatedb,
                   rolcreaterole, rolreplication
            FROM pg_roles WHERE rolname=current_user
        """)).one()

        require(
            tuple(identity[:5]) ==
            (DATABASE, role, role, "127.0.0.1", 55433)
            and identity[5] // 10000 == 17
            and not any(identity[6:]),
            f"Verified local restricted identity: {role}",
        )

        if role == RUNTIME:
            privileges = conn.execute(text("""
                SELECT
                    pg_has_role(
                        current_user,
                        'smb_pos_m0_migrator', 'MEMBER'
                    ),
                    has_schema_privilege(
                        current_user, 'public', 'CREATE'
                    ),
                    has_database_privilege(
                        current_user, current_database(), 'CREATE'
                    )
            """)).one()

            require(
                tuple(privileges) == (False, False, False),
                "Restricted runtime privileges",
            )


    def parallel(first, second):
        barrier = Barrier(2, timeout=10)

        def worker(operation):
            barrier.wait()

            try:
                return 200, operation()
            except HTTPException as exc:
                return exc.status_code, None

        with ThreadPoolExecutor(max_workers=2) as executor:
            a = executor.submit(worker, first)
            b = executor.submit(worker, second)
            return a.result(timeout=45), b.result(timeout=45)


    def p95(values):
        ordered = sorted(values)
        return ordered[math.ceil(len(ordered) * 0.95) - 1]


    def install_metrics(engine):
        @event.listens_for(engine, "checkout")
        def checkout(*args):
            if getattr(metrics, "active", False):
                metrics.checkouts += 1

        @event.listens_for(engine, "before_cursor_execute")
        def sql(conn, cursor, statement, params, context, many):
            if getattr(metrics, "active", False):
                metrics.statements += 1

                if "insert into public.admin_audit_events" in (
                    " ".join(statement.lower().split())
                ):
                    metrics.audit_inserts += 1

        @event.listens_for(engine, "begin")
        def begin(conn):
            if getattr(metrics, "active", False):
                metrics.started = perf_counter()

        @event.listens_for(engine, "commit")
        def commit(conn):
            if (
                getattr(metrics, "active", False)
                and metrics.started is not None
            ):
                metrics.precommit_ms += (
                    perf_counter() - metrics.started
                ) * 1000
                metrics.started = None


    def measure(operation):
        metrics.active = True
        metrics.checkouts = 0
        metrics.statements = 0
        metrics.audit_inserts = 0
        metrics.precommit_ms = 0
        metrics.started = None

        start = perf_counter()

        try:
            result = operation()

            return result, {
                "latency_ms": (perf_counter() - start) * 1000,
                "precommit_ms": metrics.precommit_ms,
                "sql": metrics.statements,
                "checkouts": metrics.checkouts,
                "audit_inserts": metrics.audit_inserts,
            }

        finally:
            metrics.active = False


    def summarize(label, samples):
        lines.append(f"\nPERFORMANCE: {label}")
        lines.append(f"Samples: {len(samples)}")

        for key in (
            "latency_ms",
            "precommit_ms",
            "sql",
            "checkouts",
            "audit_inserts",
        ):
            values = [sample[key] for sample in samples]

            lines.append(
                f"{key}: "
                f"p50={statistics.median(values):.2f}, "
                f"p95={p95(values):.2f}, "
                f"min={min(values):.2f}, "
                f"max={max(values):.2f}"
            )


    def run():
        nonlocal phase

        require(sys.stdin.isatty(), "Interactive terminal")

        require(
            input(f"Type {DATABASE}: ").strip() == DATABASE,
            "Exact local database confirmed",
        )

        require(
            input("Type COMMIT SYNTHETIC to approve fixture: ").strip()
            == "COMMIT SYNTHETIC",
            "Explicit synthetic fixture authorization",
        )

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            admin_password = secure_password("Local migrator password: ")
            runtime_password = secure_password("Local runtime password: ")

        require(
            bool(admin_password and runtime_password),
            "Credentials supplied privately",
        )

        admin = engine_for(ADMIN, admin_password)
        runtime = engine_for(RUNTIME, runtime_password)

        del admin_password, runtime_password

        with runtime.connect() as conn:
            verify(conn, RUNTIME)

        business_id = uuid4()
        role_id = uuid4()
        actor_id = uuid4()
        marker = uuid4().hex[:12]

        lines.append(f"Business ID: {business_id}")
        lines.append(f"Actor ID: {actor_id}")
        lines.append(f"Fixture marker: {marker}")

        phase = "fixture provisioning"

        with admin.begin() as conn:
            verify(conn, ADMIN)

            require(
                conn.execute(text(
                    "SELECT version_num FROM public.alembic_version"
                )).scalar_one() == HEAD,
                "Exact migration revision",
            )

            require(
                conn.execute(text("""
                    SELECT pg_get_userbyid(datdba)
                    FROM pg_database
                    WHERE datname=current_database()
                """)).scalar_one() == ADMIN,
                "Expected database owner",
            )

            # Serialize this runner's fixture provisioning.
            conn.execute(text(
                "SELECT pg_advisory_xact_lock(5005363)"
            ))

            require(
                conn.execute(text("""
                    SELECT count(*) FROM public.businesses
                    WHERE name LIKE :prefix
                """), {"prefix": PREFIX + "%"}).scalar_one() == 0,
                "No previous final verification fixture",
            )

            selected = {
                row.name: row.id
                for row in conn.execute(text("""
                    SELECT id, name FROM public.permissions
                    WHERE name LIKE 'suppliers.%'
                """))
                if row.name in PERMISSIONS
            }

            require(
                set(selected) == PERMISSIONS,
                "All six supplier permissions available",
            )

            conn.execute(text("""
                INSERT INTO public.businesses
                    (id,name,status)
                VALUES (:id,:name,'active')
            """), {
                "id": business_id,
                "name": PREFIX + marker,
            })

            conn.execute(text("""
                INSERT INTO public.roles
                    (id,business_id,name,is_owner)
                VALUES (:id,:business,'Owner',true)
            """), {
                "id": role_id,
                "business": business_id,
            })

            conn.execute(text("""
                INSERT INTO public.profiles
                    (id,business_id,role_id,name,
                     status,is_platform_admin)
                VALUES
                    (:id,:business,:role,
                     'Synthetic Final Verification Actor',
                     'active',false)
            """), {
                "id": actor_id,
                "business": business_id,
                "role": role_id,
            })

            for permission_id in selected.values():
                conn.execute(text("""
                    INSERT INTO public.role_permissions
                        (business_id,role_id,permission_id)
                    VALUES (:business,:role,:permission)
                    ON CONFLICT DO NOTHING
                """), {
                    "business": business_id,
                    "role": role_id,
                    "permission": permission_id,
                })

        lines.append("PASS: Dedicated synthetic fixture committed")

        phase = "actor resolution"

        with Session(runtime) as db:
            bind_verified_actor(db, actor_id)
            actor = resolve_actor(db, str(actor_id))

        require(
            actor.id == actor_id
            and actor.business_id == business_id
            and actor.role_id == role_id
            and actor.session_epoch is not None
            and not actor.is_platform_admin,
            "Production actor resolution",
        )

        factory = sessionmaker(runtime)

        def local_session(current_actor):
            if current_actor != actor:
                raise RuntimeError("Unexpected actor")
            return tenant_session(current_actor, factory)

        def snapshot():
            with admin.connect() as conn:
                conn.execute(text(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ READ ONLY"
                ))

                conn.execute(text("""
                    SELECT set_config('app.actor_id', :actor, true),
                           set_config('app.business_id', :business, true)
                """), {
                    "actor": str(actor_id),
                    "business": str(business_id),
                })

                params = {"business": business_id}

                rows = conn.execute(text("""
                    SELECT id,supplier_code,status,version
                    FROM public.suppliers
                    WHERE business_id=:business
                    ORDER BY supplier_code
                """), params).all()

                events = conn.execute(text("""
                    SELECT actor_id,action,target_id,details
                    FROM public.admin_audit_events
                    WHERE business_id=:business
                """), params).all()

                requests = conn.execute(text("""
                    SELECT request_key,result
                    FROM public.master_data_requests
                    WHERE business_id=:business
                """), params).all()

                counter = conn.execute(text("""
                    SELECT last_value
                    FROM public.supplier_code_counters
                    WHERE business_id=:business
                """), params).scalar_one_or_none()

                return rows, events, requests, counter

        install_metrics(runtime)

        with patch.object(
            suppliers, "tenant_session",
            side_effect=local_session,
        ), patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ):
            phase = "concurrent same-key registration"

            key = uuid4()
            payload = SupplierCreate(
                name=f"Synthetic Concurrent {marker}"
            )

            create = lambda: suppliers.create_supplier(
                payload, actor, key
            )

            a, b = parallel(create, create)

            require(
                a[0] == b[0] == 200
                and a[1].id == b[1].id
                and a[1].supplier_code == b[1].supplier_code
                == "SUP-000001",
                "Same-key registration returns one identity",
            )

            supplier_id = a[1].id

            rows, events, requests, counter = snapshot()

            require(
                len(rows) == len(events) == len(requests) == 1
                and counter == 1
                and events[0].action == "supplier.created"
                and events[0].target_id == supplier_id
                and events[0].actor_id == actor_id,
                "One supplier, one audit, one reservation, one code",
            )

            phase = "concurrent different-key registration"

            a, b = parallel(
                lambda: suppliers.create_supplier(
                    SupplierCreate(name=f"Synthetic A {marker}"),
                    actor, uuid4(),
                ),
                lambda: suppliers.create_supplier(
                    SupplierCreate(name=f"Synthetic B {marker}"),
                    actor, uuid4(),
                ),
            )

            require(
                a[0] == b[0] == 200
                and a[1].id != b[1].id
                and {a[1].supplier_code, b[1].supplier_code}
                == {"SUP-000002", "SUP-000003"},
                "Independent concurrent registrations",
            )

            rows, events, requests, counter = snapshot()

            require(
                len(rows) == len(events) == len(requests) == 3
                and counter == 3,
                "Concurrent numbering and audit consistency",
            )

            phase = "competing supplier mutations"

            cases = [
                (
                    "update",
                    1,
                    "active",
                    lambda: suppliers.update_supplier(
                        supplier_id,
                        SupplierVersionedUpdate(
                            version=1, notes="Concurrent A"
                        ),
                        actor,
                    ),
                    lambda: suppliers.update_supplier(
                        supplier_id,
                        SupplierVersionedUpdate(
                            version=1, notes="Concurrent B"
                        ),
                        actor,
                    ),
                ),
                (
                    "archive",
                    2,
                    "archived",
                    lambda: suppliers.archive_supplier(
                        supplier_id,
                        SupplierArchive(version=2),
                        actor,
                    ),
                    lambda: suppliers.archive_supplier(
                        supplier_id,
                        SupplierArchive(version=2),
                        actor,
                    ),
                ),
                (
                    "reactivate",
                    3,
                    "active",
                    lambda: suppliers.reactivate_supplier(
                        supplier_id,
                        SupplierReactivate(version=3),
                        actor,
                    ),
                    lambda: suppliers.reactivate_supplier(
                        supplier_id,
                        SupplierReactivate(version=3),
                        actor,
                    ),
                ),
            ]

            for label, version, status, first, second in cases:
                before = snapshot()
                results = parallel(first, second)

                require(
                    sorted(result[0] for result in results)
                    == [200, 409],
                    f"Concurrent {label}: one success and one conflict",
                )

                rows, events, requests, counter = snapshot()

                target = next(
                    row for row in rows if row.id == supplier_id
                )

                require(
                    target.version == version + 1
                    and target.status == status
                    and target.supplier_code == "SUP-000001"
                    and len(events) == len(before[1]) + 1
                    and counter == 3,
                    f"Concurrent {label}: one version and audit increment",
                )

            phase = "replay and no-op verification"

            before = snapshot()

            replay = create()

            require(
                replay.id == supplier_id
                and replay.version == 1,
                "Replay preserves original registration result",
            )

            suppliers.update_supplier(
                supplier_id,
                SupplierVersionedUpdate(version=4),
                actor,
            )

            after = snapshot()

            require(
                before[0] == after[0]
                and len(before[1]) == len(after[1])
                and before[2] == after[2]
                and before[3] == after[3],
                "Replay and no-op create no additional state or audit",
            )

            phase = "performance measurements"

            # Two warm-up rounds, excluded from measurements.
            for index in range(2):
                row = suppliers.create_supplier(
                    SupplierCreate(
                        name=f"Synthetic Warmup {marker} {index}"
                    ),
                    actor, uuid4(),
                )

                suppliers.update_supplier(
                    row.id,
                    SupplierVersionedUpdate(
                        version=1, notes="Warmup update"
                    ),
                    actor,
                )

            create_samples = []
            update_samples = []
            archive_samples = []
            reactivate_samples = []

            for index in range(20):
                row, sample = measure(
                    lambda: suppliers.create_supplier(
                        SupplierCreate(
                            name=f"Synthetic Perf {marker} {index}"
                        ),
                        actor, uuid4(),
                    )
                )
                create_samples.append(sample)

                _, sample = measure(
                    lambda: suppliers.update_supplier(
                        row.id,
                        SupplierVersionedUpdate(
                            version=1, notes="Measured update"
                        ),
                        actor,
                    )
                )
                update_samples.append(sample)

                _, sample = measure(
                    lambda: suppliers.archive_supplier(
                        row.id,
                        SupplierArchive(version=2),
                        actor,
                    )
                )
                archive_samples.append(sample)

                _, sample = measure(
                    lambda: suppliers.reactivate_supplier(
                        row.id,
                        SupplierReactivate(version=3),
                        actor,
                    )
                )
                reactivate_samples.append(sample)

            for label, samples in (
                ("Registration", create_samples),
                ("Update", update_samples),
                ("Archive", archive_samples),
                ("Reactivation", reactivate_samples),
            ):
                summarize(label, samples)

                require(
                    all(
                        sample["audit_inserts"] == 1
                        for sample in samples
                    ),
                    f"{label}: one audit INSERT per measured mutation",
                )

        phase = "final reconciliation"

        rows, events, requests, counter = snapshot()

        require(
            len(rows) == len(requests) == counter == 25,
            "Final supplier, reservation and counter counts",
        )

        require(
            len(events) == 90,
            "Exactly 90 committed audit events",
        )

        require(
            Counter(row.action for row in events) == {
                "supplier.created": 25,
                "supplier.updated": 23,
                "supplier.archived": 21,
                "supplier.reactivated": 21,
            },
            "Exact audit action counts",
        )

        require(
            all(row.actor_id == actor_id for row in events),
            "All audit events attributed to synthetic actor",
        )

        require(
            len({row.supplier_code for row in rows}) == 25
            and {row.supplier_code for row in rows}
            == {f"SUP-{index:06d}" for index in range(1, 26)},
            "Unique sequential supplier codes",
        )

        require(
            all(isinstance(row.result, dict) for row in requests),
            "All registration requests completed",
        )

        by_target = Counter(
            (row.target_id, row.action) for row in events
        )

        require(
            all(
                by_target[(row.id, "supplier.created")] == 1
                for row in rows
            ),
            "Exactly one creation event per supplier",
        )

        require(
            all(
                row.status == "active"
                for row in rows
            ),
            "All synthetic suppliers remain active",
        )

        phase = "historical inactive supplier verification"

        before = snapshot()

        targets = [
            row for row in before[0]
            if row.supplier_code in ("SUP-000002", "SUP-000003")
        ]

        require(
            len(targets) == 2
            and all(row.status == "active" for row in targets),
            "Two dedicated synthetic lifecycle targets available",
        )

        # Reproduce historical inactive records inside this
        # runner's own synthetic tenant only.
        with admin.begin() as conn:
            verify(conn, ADMIN)

            conn.execute(text("""
                SELECT set_config('app.actor_id', :actor, true),
                       set_config('app.business_id', :business, true)
            """), {
                "actor": str(actor_id),
                "business": str(business_id),
            })

            for target in targets:
                changed = conn.execute(text("""
                    UPDATE public.suppliers
                    SET status = 'inactive'
                    WHERE id = :id
                      AND business_id = :business
                      AND status = 'active'
                      AND version = :version
                    RETURNING id
                """), {
                    "id": target.id,
                    "business": business_id,
                    "version": target.version,
                }).scalar_one()

                require(
                    changed == target.id,
                    "Synthetic historical status prepared",
                )

        inactive_before = snapshot()

        with patch.object(
            suppliers, "tenant_session",
            side_effect=local_session,
        ):
            first, second = targets

            try:
                suppliers.update_supplier(
                    first.id,
                    SupplierVersionedUpdate(
                        version=first.version,
                        notes="Inactive update must fail",
                    ),
                    actor,
                )
            except HTTPException as exc:
                require(
                    exc.status_code == 409,
                    "Inactive supplier editing rejected",
                )
            else:
                raise RuntimeError("Inactive supplier editing succeeded")

            require(
                snapshot() == inactive_before,
                "Rejected inactive edit preserves state",
            )

            results = parallel(
                lambda: suppliers.reactivate_supplier(
                    first.id,
                    SupplierReactivate(version=first.version),
                    actor,
                ),
                lambda: suppliers.reactivate_supplier(
                    first.id,
                    SupplierReactivate(version=first.version),
                    actor,
                ),
            )

            require(
                sorted(result[0] for result in results) == [200, 409],
                "Concurrent inactive reactivation: one success",
            )

            results = parallel(
                lambda: suppliers.archive_supplier(
                    second.id,
                    SupplierArchive(version=second.version),
                    actor,
                ),
                lambda: suppliers.archive_supplier(
                    second.id,
                    SupplierArchive(version=second.version),
                    actor,
                ),
            )

            require(
                sorted(result[0] for result in results) == [200, 409],
                "Concurrent inactive archive: one success",
            )

        after = snapshot()

        require(
            len(after[0]) == len(before[0])
            and after[2] == before[2]
            and after[3] == before[3]
            and len(after[1]) == len(before[1]) + 2,
            "Inactive transitions preserve identity and counters",
        )

        for target, status, action in (
            (first, "active", "supplier.reactivated"),
            (second, "archived", "supplier.archived"),
        ):
            current = next(
                row for row in after[0] if row.id == target.id
            )

            require(
                current.status == status
                and current.version == target.version + 1
                and current.supplier_code == target.supplier_code,
                f"Inactive transition to {status}: exact final state",
            )

            matching = [
                event for event in after[1]
                if event.target_id == target.id
                and event.action == action
            ]

            require(
                len(matching) == 1
                and matching[0].actor_id == actor_id
                and matching[0].details["previous_status"] == "inactive"
                and matching[0].details["status"] == status
                and matching[0].details["previous_version"] == target.version
                and matching[0].details["version"] == target.version + 1,
                f"Inactive transition to {status}: exact audit metadata",
            )

        lines.append(
            "PASS: Historical inactive supplier lifecycle reconciled"
        )

        lines.append(
            "LIMITATION: Local service-level measurements only. "
            "No HTTP, provider authentication or network latency."
        )
        lines.append(
            "LIMITATION: precommit_ms excludes actual database "
            "commit completion; latency_ms includes service commit."
        )
        lines.append(
            "LIMITATION: No matched pre-audit benchmark collected. "
            "No production latency or overhead claim."
        )
        lines.append(
            "LIMITATION: Concurrent calls start together; "
            "lock-wait duration is not independently instrumented."
        )


    exit_code = 1

    try:
        lines.append(
            "Runner SHA256: " +
            hashlib.sha256(
                Path(__file__).read_bytes()
            ).hexdigest()
        )

        from tests.m1.rev005_source_provenance import (
            capture_source_provenance,
        )

        provenance = capture_source_provenance()
        lines.extend(provenance)

        run()

        require(
            capture_source_provenance() == provenance,
            "Source provenance unchanged during execution",
        )

        exit_code = 0

    except (Exception, KeyboardInterrupt) as exc:
        lines.append(f"FAILED PHASE: {phase}")
        lines.append(f"ERROR TYPE: {type(exc).__name__}")

        original = getattr(exc, "orig", None)

        if getattr(original, "sqlstate", None):
            lines.append(f"SQLSTATE: {original.sqlstate}")

        lines.append(
            "Previously committed synthetic records may remain. "
            "Do not rerun automatically."
        )

    finally:
        for engine in engines:
            engine.dispose()

        lines.append(
            "FINAL RESULT: " + ("PASS" if exit_code == 0 else "FAIL")
        )
        lines.append(f"Process exit status: {exit_code}")

        write_report(REPORT, "\n".join(lines) + "\n")

        print(f"Report created at: {REPORT}")

    raise SystemExit(exit_code)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
