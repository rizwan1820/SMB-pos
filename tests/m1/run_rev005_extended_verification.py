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
        / "REV-005-extended-audit-verification.txt")

    lines = [
        "REV-005 extended audit rollback verification",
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
            tables = (
                "suppliers",
                "supplier_categories",
                "master_data_requests",
                "supplier_code_counters",
                "admin_audit_events",
            )

            result = {}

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

                for table in tables:
                    rows = conn.execute(text(f"""
                        SELECT to_jsonb(t)::text
                        FROM public.{table} AS t
                        WHERE business_id = :business
                        ORDER BY to_jsonb(t)::text
                    """), {
                        "business": business_id,
                    }).scalars().all()

                    result[table] = (
                        len(rows),
                        hashlib.sha256(
                            repr(rows).encode("utf-8")
                        ).hexdigest(),
                    )

            return result

        fault = {
            "enabled": False,
            "injections": 0,
            "states": [],
        }

        @event.listens_for(
            runtime, "before_cursor_execute", retval=True
        )
        def inject_failure(
            conn, cursor, statement, params, context, many
        ):
            normalized = " ".join(statement.lower().split())

            if (
                fault["enabled"]
                and "insert into public.admin_audit_events"
                in normalized
            ):
                if many or not isinstance(params, dict):
                    raise RuntimeError(
                        "Unexpected audit parameter structure"
                    )

                if "action" not in params:
                    raise RuntimeError(
                        "Audit action parameter missing"
                    )

                params = dict(params)
                params["action"] = None
                fault["injections"] += 1

            return statement, params

        @event.listens_for(runtime, "handle_error")
        def record_sqlstate(context):
            if fault["enabled"]:
                fault["states"].append(
                    getattr(
                        context.original_exception,
                        "sqlstate",
                        None,
                    )
                )

        @event.listens_for(runtime, "commit")
        def reject_unexpected_commit(conn):
            if fault["enabled"]:
                raise RuntimeError(
                    "Unexpected commit during injected failure"
                )

        def verify_failure(label, operation):
            nonlocal phase

            phase = label
            before = snapshot()

            fault["injections"] = 0
            fault["states"] = []
            fault["enabled"] = True

            rejected = False

            try:
                operation()
            except HTTPException as exc:
                rejected = exc.status_code == 400
            except DBAPIError:
                rejected = True
            finally:
                fault["enabled"] = False

            require(
                rejected,
                f"{label}: operation rejected",
            )

            require(
                fault["injections"] == 1
                and fault["states"] == ["23502"],
                f"{label}: actual PostgreSQL audit NOT NULL failure",
            )

            require(
                snapshot() == before,
                f"{label}: all five table snapshots unchanged",
            )

        def mutate_category(category_id, payload, archive=False):
            with local_session(actor) as db:
                result = categories.mutate_category_in_transaction(
                    db,
                    category_id,
                    payload,
                    actor,
                    archive=archive,
                )
                db.commit()
                return result

        with patch.object(
            suppliers,
            "tenant_session",
            side_effect=local_session,
        ), patch.object(
            categories,
            "tenant_session",
            side_effect=local_session,
        ), patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ):
            phase = "extended fixture preparation"

            archived = suppliers.create_supplier(
                SupplierCreate(name=f"Synthetic Archived {marker}"),
                actor,
                uuid4(),
            )

            inactive = suppliers.create_supplier(
                SupplierCreate(name=f"Synthetic Inactive {marker}"),
                actor,
                uuid4(),
            )

            suppliers.archive_supplier(
                archived.id,
                SupplierArchive(version=archived.version),
                actor,
            )

            with admin.begin() as conn:
                verify(conn, ADMIN)

                conn.execute(text("""
                    SELECT set_config('app.actor_id', :actor, true),
                           set_config('app.business_id', :business, true)
                """), {
                    "actor": str(actor_id),
                    "business": str(business_id),
                })

                changed = conn.execute(text("""
                    UPDATE public.suppliers
                    SET status = 'inactive'
                    WHERE id = :id
                      AND business_id = :business
                      AND status = 'active'
                      AND version = :version
                    RETURNING id
                """), {
                    "id": inactive.id,
                    "business": business_id,
                    "version": inactive.version,
                }).scalar_one()

                require(
                    changed == inactive.id,
                    "Dedicated inactive fixture prepared",
                )

            category = categories.create_category(
                SupplierCategoryCreate(
                    name=f"Synthetic Category {marker}"
                ),
                actor,
                uuid4(),
            )

            baseline = snapshot()

            verify_failure(
                "Archived supplier reactivation",
                lambda: suppliers.reactivate_supplier(
                    archived.id,
                    SupplierReactivate(
                        version=archived.version + 1
                    ),
                    actor,
                ),
            )

            verify_failure(
                "Inactive supplier reactivation",
                lambda: suppliers.reactivate_supplier(
                    inactive.id,
                    SupplierReactivate(
                        version=inactive.version
                    ),
                    actor,
                ),
            )

            verify_failure(
                "Inactive supplier archive",
                lambda: suppliers.archive_supplier(
                    inactive.id,
                    SupplierArchive(
                        version=inactive.version
                    ),
                    actor,
                ),
            )

            verify_failure(
                "Category registration",
                lambda: categories.create_category(
                    SupplierCategoryCreate(
                        name=f"Synthetic Rejected {marker}"
                    ),
                    actor,
                    uuid4(),
                ),
            )

            verify_failure(
                "Category update",
                lambda: mutate_category(
                    category.id,
                    SupplierCategoryUpdate(
                        version=category.version,
                        name=f"Synthetic Changed {marker}",
                    ),
                ),
            )

            verify_failure(
                "Category archive",
                lambda: mutate_category(
                    category.id,
                    SupplierArchive(
                        version=category.version
                    ),
                    archive=True,
                ),
            )

            phase = "extended final reconciliation"

            require(
                snapshot() == baseline,
                "All six failed mutations preserve the baseline",
            )

            for table, value in baseline.items():
                lines.append(
                    f"{table}: rows={value[0]}, SHA256={value[1]}"
                )

        lines.append(
            "LIMITATION: Service-level verification with synthetic "
            "fixtures and intentional audit parameter fault injection."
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
