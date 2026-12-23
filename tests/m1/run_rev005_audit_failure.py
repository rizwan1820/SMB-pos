"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    import sys
    import warnings
    import hashlib
    from datetime import datetime, timezone
    from pathlib import Path
    from uuid import UUID, uuid4
    from unittest.mock import patch

    from sqlalchemy import create_engine, text, event
    from sqlalchemy.engine import URL
    from sqlalchemy.orm import Session, sessionmaker
    from sqlalchemy.exc import DBAPIError

    from app.auth.actor import resolve_actor
    from app.database.tenant_context import (
        bind_verified_actor,
        tenant_session,
    )
    from app.schemas.supplier import (
        SupplierCreate,
        SupplierVersionedUpdate,
        SupplierArchive,
    )
    from app.services import supplier_service as suppliers

    DATABASE = "smb_pos_rev005_fresh"
    HEAD = "34e5ab9c7d21"
    ADMIN = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"

    BUSINESS = UUID("a20ee03d-4d4f-49f9-8e35-234d1c419dda")
    ACTOR = UUID("ad040457-2e78-495d-97df-5255e39929b5")
    SUPPLIER = UUID("e07a4e12-3b47-4789-be8e-cd096c4cc920")

    REPORT = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-audit-failure-verification.txt")

    lines = [
        "REV-005 PostgreSQL audit failure verification",
        datetime.now(timezone.utc).isoformat(),
    ]
    engines = []
    injections = []
    sqlstates = []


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
                    "-c statement_timeout=15000 "
                    "-c lock_timeout=3000 "
                    "-c row_security=on"
                ),
            },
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
            f"Verified restricted local identity: {role}",
        )

        if role == RUNTIME:
            privileges = conn.execute(text("""
                SELECT
                    pg_has_role(current_user,
                        'smb_pos_m0_migrator', 'MEMBER'),
                    has_schema_privilege(
                        current_user, 'public', 'CREATE'),
                    has_database_privilege(
                        current_user, current_database(), 'CREATE')
            """)).one()

            require(
                tuple(privileges) == (False, False, False),
                "Restricted runtime privileges",
            )


    def snapshot(admin):
        with admin.connect() as conn:
            conn.execute(text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            ))

            conn.execute(text("""
                SELECT set_config('app.actor_id', :actor, true),
                       set_config('app.business_id', :business, true)
            """), {
                "actor": str(ACTOR),
                "business": str(BUSINESS),
            })

            data = {}

            for table in (
                "suppliers",
                "supplier_categories",
                "master_data_requests",
                "supplier_code_counters",
                "admin_audit_events",
            ):
                rows = conn.execute(text(f"""
                    SELECT to_jsonb(t)::text
                    FROM public.{table} t
                    WHERE business_id = :business
                    ORDER BY to_jsonb(t)::text
                """), {"business": BUSINESS}).scalars().all()

                data[table] = (
                    len(rows),
                    hashlib.sha256(
                        "\n".join(rows).encode("utf-8")
                    ).hexdigest(),
                )

            conn.rollback()
            return data


    def run():
        require(sys.stdin.isatty(), "Interactive terminal")

        require(
            input(f"Type {DATABASE}: ").strip() == DATABASE,
            "Exact local database confirmed",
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

        with admin.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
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

            conn.execute(text("""
                SELECT set_config('app.actor_id', :actor, true),
                       set_config('app.business_id', :business, true)
            """), {
                "actor": str(ACTOR),
                "business": str(BUSINESS),
            })

            require(
                conn.execute(text("""
                    SELECT name FROM public.businesses
                    WHERE id=:business
                """), {"business": BUSINESS}).scalar_one()
                == "Synthetic REV005 Audit 430c4016aad7",
                "Exact approved synthetic fixture",
            )

            supplier = conn.execute(text("""
                SELECT supplier_code, status, version
                FROM public.suppliers
                WHERE id=:id AND business_id=:business
            """), {
                "id": SUPPLIER,
                "business": BUSINESS,
            }).one()

            require(
                tuple(supplier) == ("SUP-000001", "active", 4),
                "Expected original supplier state",
            )

        with runtime.connect() as conn:
            verify(conn, RUNTIME)

        with Session(runtime) as db:
            bind_verified_actor(db, ACTOR)
            actor = resolve_actor(db, str(ACTOR))

        require(
            actor.id == ACTOR
            and actor.business_id == BUSINESS
            and actor.session_epoch is not None
            and not actor.is_platform_admin,
            "Production actor resolution",
        )

        factory = sessionmaker(runtime)

        def local_session(current_actor):
            if current_actor != actor:
                raise RuntimeError("Unexpected actor")
            return tenant_session(current_actor, factory)

        before = snapshot(admin)

        require(
            {key: value[0] for key, value in before.items()}
            == {
                "suppliers": 1,
                "supplier_categories": 1,
                "master_data_requests": 2,
                "supplier_code_counters": 1,
                "admin_audit_events": 7,
            },
            "Original fixture counts verified",
        )

        def fail_audit(conn, cursor, statement,
                       parameters, context, executemany):

            normalized = " ".join(statement.lower().split())

            if normalized.startswith(
                "insert into public.admin_audit_events"
            ):
                injections.append("audit insert reached")

                # PostgreSQL rejects the audit insert because
                # its required action column is NULL.
                if not isinstance(parameters, dict):
                    raise RuntimeError(
                        "Unexpected audit parameter format"
                    )

                if "action" not in parameters:
                    raise RuntimeError(
                        "Missing audit action parameter"
                    )

                parameters = dict(parameters)
                parameters["action"] = None

                return statement, parameters

            return statement, parameters

        event.listen(
            runtime,
            "before_cursor_execute",
            fail_audit,
            retval=True,
        )

        # Additional containment: prevent any unexpected
        # application commit during fault injection.
        def reject_commit(conn):
            raise RuntimeError(
                "Commit prohibited in fault verification"
            )

        event.listen(runtime, "commit", reject_commit)

        def record_database_error(context):
            state = getattr(
                context.original_exception, "sqlstate", None
            )
            sqlstates.append(state)

        event.listen(
            runtime, "handle_error", record_database_error
        )

        try:
            with patch.object(
                suppliers, "tenant_session",
                side_effect=local_session,
            ), patch(
                "app.services.master_data_request_service.fingerprint_secret",
                return_value=bytes.fromhex("66" * 32),
            ):
                cases = [
                    (
                        "Registration",
                        lambda: suppliers.create_supplier(
                            SupplierCreate(
                                name=f"Synthetic Fault {uuid4()}"
                            ),
                            actor,
                            uuid4(),
                        ),
                    ),
                    (
                        "Update",
                        lambda: suppliers.update_supplier(
                            SUPPLIER,
                            SupplierVersionedUpdate(
                                version=4,
                                name=f"Synthetic Fault {uuid4()}"
                            ),
                            actor,
                        ),
                    ),
                ]

                cases.append((
                    "Archive",
                    lambda: suppliers.archive_supplier(
                        SUPPLIER,
                        SupplierArchive(version=4),
                        actor,
                    ),
                ))

                from fastapi import HTTPException

                for label, operation in cases:
                    previous = len(injections)
                    previous_errors = len(sqlstates)

                    try:
                        operation()
                    except HTTPException as exc:
                        require(
                            exc.status_code == 400
                            and len(injections) == previous + 1,
                            f"{label}: audit failure propagated",
                        )
                    except DBAPIError as exc:
                        require(
                            getattr(exc.orig, "sqlstate", None)
                            == "23502"
                            and len(injections) == previous + 1,
                            f"{label}: PostgreSQL audit rejection",
                        )
                    else:
                        raise RuntimeError(
                            f"{label}: unexpected success"
                        )

                    require(
                        sqlstates[previous_errors:] == ["23502"],
                        f"{label}: actual PostgreSQL NOT NULL rejection",
                    )

                    require(
                        snapshot(admin) == before,
                        f"{label}: all five table snapshots unchanged",
                    )

        finally:
            event.remove(runtime, "commit", reject_commit)
            event.remove(
                runtime, "handle_error", record_database_error
            )
            event.remove(
                runtime, "before_cursor_execute", fail_audit
            )

        require(
            len(injections) == 3,
            "Three production audit insertion paths exercised",
        )

        require(
            snapshot(admin) == before,
            "Final supplier, category, request, counter "
            "and audit integrity",
        )


    exit_code = 1

    try:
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
        lines.append(f"ERROR TYPE: {type(exc).__name__}")

        if isinstance(exc, DBAPIError):
            lines.append(
                f"SQLSTATE: {getattr(exc.orig, 'sqlstate', None)}"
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
