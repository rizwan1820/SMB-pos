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
    from uuid import uuid4, UUID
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
    from app.services import supplier_category_service as categories
    from app.schemas.supplier import (
        SupplierCategoryCreate,
        SupplierCategoryUpdate,
    )
    from sqlalchemy.exc import DBAPIError

    DATABASE = "smb_pos_rev005_fresh"
    HEAD = "34e5ab9c7d21"
    ADMIN = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"
    PREFIX = "Synthetic REV005 Extended Audit "

    PERMISSIONS = {
        "suppliers.read",
        "suppliers.create",
        "suppliers.update",
        "suppliers.archive",
        "suppliers.reactivate",
        "suppliers.category.manage",
    }

    REPORT = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-live-exhaustion-verification.txt")

    lines = [
        "REV-005 live counter exhaustion verification",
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

        import os

        require(
            not any(
                value for name, value in os.environ.items()
                if name.upper().startswith("PG")
            ),
            "No PostgreSQL environment overrides",
        )

        require(
            not any(os.environ.get(name) for name in (
                "M0_TEST_MODE",
                "LOCAL_BENCHMARK_MODE",
                "REV005_VERIFY_MODE",
                "M0_RUNNER_TEST_MODE",
            )),
            "No conflicting verification modes",
        )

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

        business_id = UUID(
            "3e79fc73-f054-4258-a552-cd51b3190a4d"
        )
        actor_id = UUID(
            "6ca9d17c-273c-4da5-912b-da89117a762f"
        )
        role_id = UUID(
            "c0e40367-e762-4710-8246-07d1ad4a7b32"
        )

        require(
            input("Type TEMPORARY SYNTHETIC GRANT: ").strip()
            == "TEMPORARY SYNTHETIC GRANT",
            "Temporary synthetic permission authorized",
        )

        def bind(conn):
            conn.execute(text("""
                SELECT set_config('app.actor_id', :actor, true),
                       set_config('app.business_id', :business, true)
            """), {
                "actor": str(actor_id),
                "business": str(business_id),
            })

        params = {
            "business": business_id,
            "actor": actor_id,
            "role": role_id,
        }

        phase = "fixture validation"

        with admin.connect() as conn:
            verify(conn, ADMIN)
            bind(conn)

            require(
                conn.execute(text(
                    "SELECT version_num FROM public.alembic_version"
                )).scalar_one() == HEAD,
                "Expected migration revision",
            )

            require(
                conn.execute(text("""
                    SELECT pg_get_userbyid(datdba)
                    FROM pg_database
                    WHERE datname=current_database()
                """)).scalar_one() == ADMIN,
                "Expected database owner",
            )

            require(
                conn.execute(text("""
                    SELECT count(*)
                    FROM public.businesses b
                    JOIN public.profiles p
                      ON p.business_id=b.id
                    JOIN public.roles r
                      ON r.id=p.role_id
                     AND r.business_id=b.id
                    WHERE b.id=:business
                      AND b.name='Synthetic REV005 Tenant 3'
                      AND b.status='active'
                      AND p.id=:actor
                      AND p.status='active'
                      AND NOT p.is_platform_admin
                      AND r.id=:role
                      AND r.is_owner
                """), params).scalar_one() == 1,
                "Exact synthetic tenant and owner verified",
            )

        def snapshot():
            result = {}

            with admin.connect() as conn:
                conn.execute(text(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ READ ONLY"
                ))
                bind(conn)

                for table in (
                    "suppliers",
                    "supplier_categories",
                    "master_data_requests",
                    "supplier_code_counters",
                    "admin_audit_events",
                    "role_permissions",
                ):
                    rows = conn.execute(text(f"""
                        SELECT to_jsonb(t)::text
                        FROM public.{table} t
                        WHERE business_id=:business
                        ORDER BY to_jsonb(t)::text
                    """), params).scalars().all()

                    result[table] = (
                        len(rows),
                        hashlib.sha256(
                            repr(rows).encode("utf-8")
                        ).hexdigest(),
                    )

                counter = conn.execute(text("""
                    SELECT last_value
                    FROM public.supplier_code_counters
                    WHERE business_id=:business
                """), params).scalar_one()

                require(
                    counter == 9223372036854775807,
                    "Counter remains at BIGINT maximum",
                )

            return result

        original = snapshot()

        require(
            original["suppliers"][0] == 0
            and original["role_permissions"][0] == 0,
            "Expected empty supplier and permission fixture",
        )

        states = []
        audit_attempts = []
        commits = []
        testing = False

        @event.listens_for(runtime, "handle_error")
        def capture_error(context):
            if testing:
                error = context.original_exception
                states.append((
                    getattr(error, "sqlstate", None),
                    getattr(
                        getattr(error, "diag", None),
                        "message_primary",
                        None,
                    ),
                ))

        @event.listens_for(runtime, "before_cursor_execute")
        def capture_audit(
            conn, cursor, statement, parameters, context, many
        ):
            if testing and "insert into public.admin_audit_events" in (
                " ".join(statement.lower().split())
            ):
                audit_attempts.append(True)

        @event.listens_for(runtime, "commit")
        def reject_commit(conn):
            if testing:
                commits.append(True)
                raise RuntimeError("Unexpected service commit")

        phase = "temporary permission provisioning"
        granted = False

        try:
            with admin.begin() as conn:
                bind(conn)

                permission_id = conn.execute(text("""
                    SELECT id FROM public.permissions
                    WHERE name='suppliers.create'
                """)).scalar_one()

                grant_params = {
                    **params,
                    "permission": permission_id,
                }

                conn.execute(text("""
                    INSERT INTO public.role_permissions
                        (business_id,role_id,permission_id)
                    VALUES (:business,:role,:permission)
                """), grant_params)

            granted = True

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

            baseline = snapshot()
            phase = "actual service counter exhaustion"

            key = uuid4()
            payload = SupplierCreate(
                name=f"Synthetic Exhaustion {uuid4().hex[:12]}"
            )

            with patch.object(
                suppliers,
                "tenant_session",
                side_effect=local_session,
            ), patch(
                "app.services.master_data_request_service.fingerprint_secret",
                return_value=bytes.fromhex("66" * 32),
            ):
                for attempt in range(2):
                    states.clear()
                    audit_attempts.clear()
                    commits.clear()
                    rejected = False
                    testing = True

                    try:
                        suppliers.create_supplier(
                            payload, actor, key
                        )
                    except HTTPException as exc:
                        rejected = (
                            exc.status_code == 409
                            and exc.detail ==
                            "Supplier code sequence exhausted"
                        )
                    finally:
                        testing = False

                    require(
                        rejected,
                        f"Attempt {attempt + 1}: exact HTTP 409",
                    )

                    require(
                        states == [(
                            "22003",
                            "Supplier code sequence exhausted",
                        )],
                        "Actual PostgreSQL exhaustion confirmed",
                    )

                    require(
                        not audit_attempts and not commits,
                        "No audit insertion or commit attempted",
                    )

                    require(
                        snapshot() == baseline,
                        "All protected table snapshots unchanged",
                    )

        finally:
            testing = False

            if granted:
                with admin.begin() as conn:
                    bind(conn)

                    removed = conn.execute(text("""
                        DELETE FROM public.role_permissions
                        WHERE business_id=:business
                          AND role_id=:role
                          AND permission_id=:permission
                        RETURNING permission_id
                    """), grant_params).scalar_one()

                    require(
                        removed == permission_id,
                        "Temporary permission removed",
                    )

        phase = "final reconciliation"

        require(
            snapshot() == original,
            "Original synthetic fixture fully preserved",
        )

        lines.append(
            "LIMITATION: Local production service invocation; "
            "not an HTTP transport test."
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
