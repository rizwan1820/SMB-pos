"""Explicit owner-run verification; importing this module performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report, safe_error
    from pathlib import Path
    from uuid import uuid4
    from collections import Counter
    from unittest.mock import patch

    from sqlalchemy import create_engine, text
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
        SupplierCategoryCreate,
        SupplierCategoryUpdate,
    )
    from app.services import supplier_service as suppliers
    from app.services import supplier_category_service as categories


    DATABASE = "smb_pos_rev005_fresh"
    HEAD = "34e5ab9c7d21"
    ADMIN = "smb_pos_m0_migrator"
    RUNTIME = "smb_pos_m0_runtime"

    PERMISSIONS = {
        "suppliers.read",
        "suppliers.create",
        "suppliers.update",
        "suppliers.archive",
        "suppliers.reactivate",
        "suppliers.category.manage",
    }

    report = new_report_path(Path.home() / "Desktop" / "REV-005"
        / "REV-005-final-audit-integration.txt")

    lines = []
    engines = []
    phase = "initialization"

    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    def passed(message):
        lines.append("PASS: " + message)

    def engine_for(role):
        engine = create_engine(
            URL.create(
                "postgresql+psycopg",
                username=role,
                password=secure_password(f"{role} password: "),
                host="127.0.0.1",
                port=55433,
                database=DATABASE,
            ),
            connect_args={
                "sslmode": "disable",
                "connect_timeout": 5,
            },
            hide_parameters=True,
        )
        engines.append(engine)
        return engine

    def verify(conn, role):
        row = conn.execute(text("""
            SELECT current_database(), current_user,
                   session_user, host(inet_server_addr()),
                   inet_server_port(),
                   current_setting('server_version_num')::integer,
                   rolsuper, rolbypassrls, rolcreatedb,
                   rolcreaterole, rolreplication
            FROM pg_roles WHERE rolname=current_user
        """)).one()

        require(
            tuple(row[:5]) == (
                DATABASE, role, role, "127.0.0.1", 55433
            ) and row[5] // 10000 == 17,
            "Unexpected database identity",
        )

        require(not any(row[6:]), "Unsafe database role flags")

        if role == ADMIN:
            owner = conn.execute(text("""
                SELECT pg_get_userbyid(relowner)
                FROM pg_class
                WHERE oid = 'public.roles'::regclass
            """)).scalar_one()

            require(owner == ADMIN, "Unexpected role table owner")

        if role == RUNTIME:
            require(not any(row[6:]), "Unsafe runtime flags")

            privileges = conn.execute(text("""
                SELECT
                    pg_has_role(
                        current_user,
                        'smb_pos_m0_migrator',
                        'MEMBER'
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
                "Unsafe runtime privileges",
            )

    def run():
        nonlocal phase

        admin = engine_for(ADMIN)
        runtime = engine_for(RUNTIME)
        factory = sessionmaker(runtime)

        with runtime.connect() as conn:
            verify(conn, RUNTIME)

        passed("Restricted runtime identity verified")

        business_id = uuid4()
        role_id = uuid4()
        actor_id = uuid4()
        category_key = uuid4()
        supplier_key = uuid4()

        marker = uuid4().hex[:12]

        lines.append(f"Fixture marker: {marker}")
        lines.append(f"Business ID: {business_id}")
        lines.append(f"Actor ID: {actor_id}")

        phase = "fixture provisioning"

        with admin.begin() as conn:
            verify(conn, ADMIN)

            require(
                conn.execute(text(
                    "SELECT version_num FROM public.alembic_version"
                )).scalar_one() == HEAD,
                "Unexpected migration revision",
            )

            require(
                conn.execute(text("""
                    SELECT count(*) FROM public.businesses
                    WHERE name LIKE 'Synthetic REV005 Audit %'
                """)).scalar_one() == 0,
                "Audit fixture already exists; do not rerun",
            )

            permissions = conn.execute(text("""
                SELECT id, name FROM public.permissions
                WHERE name LIKE 'suppliers.%'
            """)).all()

            selected = {
                row.name: row.id
                for row in permissions
                if row.name in PERMISSIONS
            }

            require(
                set(selected) == PERMISSIONS,
                "Required permissions unavailable",
            )

            conn.execute(text("""
                INSERT INTO public.businesses
                    (id, name, status)
                VALUES (:id, :name, 'active')
            """), {
                "id": business_id,
                "name": f"Synthetic REV005 Audit {marker}",
            })

            conn.execute(text("""
                INSERT INTO public.roles
                    (id, business_id, name, is_owner)
                VALUES (:id, :business, 'Owner', true)
            """), {
                "id": role_id,
                "business": business_id,
            })

            conn.execute(text("""
                INSERT INTO public.profiles
                    (id, business_id, role_id, name,
                     status, is_platform_admin)
                VALUES
                    (:id, :business, :role,
                     'Synthetic Audit Actor', 'active', false)
            """), {
                "id": actor_id,
                "business": business_id,
                "role": role_id,
            })

            for permission_id in selected.values():
                conn.execute(text("""
                    INSERT INTO public.role_permissions
                        (business_id, role_id, permission_id)
                    VALUES (:business, :role, :permission)
                    ON CONFLICT DO NOTHING
                """), {
                    "business": business_id,
                    "role": role_id,
                    "permission": permission_id,
                })

            grants = set(conn.execute(text("""
                SELECT p.name
                FROM public.role_permissions rp
                JOIN public.permissions p
                  ON p.id = rp.permission_id
                WHERE rp.business_id = :business
                  AND rp.role_id = :role
            """), {
                "business": business_id,
                "role": role_id,
            }).scalars())

            require(
                PERMISSIONS <= grants,
                "Required fixture grants missing",
            )

        passed("Dedicated synthetic tenant and grants committed")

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
            "Unexpected resolved actor",
        )

        passed("Synthetic actor resolved through production logic")

        def local_session(current_actor):
            require(
                current_actor.id == actor_id
                and current_actor.business_id == business_id,
                "Unexpected actor in integration session",
            )
            return tenant_session(current_actor, factory)

        phase = "production mutations"

        category_payload = SupplierCategoryCreate(
            name=f"Synthetic Hardware {marker}"
        )

        # Only database routing and the test fingerprint secret
        # are substituted. Authorization and audit remain real.
        with patch.object(
            suppliers, "tenant_session",
            side_effect=local_session,
        ), patch.object(
            categories, "tenant_session",
            side_effect=local_session,
        ), patch(
            "app.services.master_data_request_service.fingerprint_secret",
            return_value=bytes.fromhex("66" * 32),
        ):

            category = categories.create_category(
                category_payload, actor, category_key
            )

            category_id = category.id
            lines.append(f"Category ID: {category_id}")

            replay_category = categories.create_category(
                category_payload, actor, category_key
            )

            require(
                replay_category.id == category_id,
                "Category replay mismatch",
            )

            passed("Category registration and replay")

            supplier_payload = SupplierCreate(
                name=f"Synthetic Supplier {marker}",
                category_id=category_id,
                phone="03001234567",
                email="synthetic@example.com",
                cnic="0012345678901",
                ntn="0012345",
                strn="0098765",
                address="Synthetic private address",
            )

            supplier = suppliers.create_supplier(
                supplier_payload, actor, supplier_key
            )

            supplier_id = supplier.id
            supplier_code = supplier.supplier_code

            lines.append(f"Supplier ID: {supplier_id}")
            lines.append(f"Supplier code: {supplier_code}")

            replay_supplier = suppliers.create_supplier(
                supplier_payload, actor, supplier_key
            )

            require(
                replay_supplier.id == supplier_id
                and replay_supplier.supplier_code == supplier_code,
                "Supplier replay mismatch",
            )

            passed("Supplier registration and replay")

            suppliers.update_supplier(
                supplier_id,
                SupplierVersionedUpdate(
                    version=1,
                    phone="03101234567",
                    notes="Synthetic confidential notes",
                ),
                actor,
            )

            passed("Supplier update")

            suppliers.archive_supplier(
                supplier_id, SupplierArchive(version=2), actor
            )

            passed("Supplier archive")

            suppliers.reactivate_supplier(
                supplier_id, SupplierReactivate(version=3), actor
            )

            passed("Supplier reactivation")

            with local_session(actor) as db:
                categories.mutate_category_in_transaction(
                    db, category_id,
                    SupplierCategoryUpdate(
                        version=1,
                        name=f"Synthetic Electrical {marker}",
                    ),
                    actor,
                )
                db.commit()

            passed("Category update")

            with local_session(actor) as db:
                categories.mutate_category_in_transaction(
                    db, category_id,
                    SupplierArchive(version=2),
                    actor, archive=True,
                )
                db.commit()

            passed("Category archive")

        phase = "post-commit reconciliation"

        with admin.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            verify(conn, ADMIN)

            events = conn.execute(text("""
                SELECT business_id, actor_id, action,
                       target_id, details, created_at
                FROM public.admin_audit_events
                WHERE business_id = :business
            """), {"business": business_id}).all()

            expected = {
                "supplier.created",
                "supplier.updated",
                "supplier.archived",
                "supplier.reactivated",
                "supplier_category.created",
                "supplier_category.updated",
                "supplier_category.archived",
            }

            require(
                Counter(row.action for row in events)
                == Counter({action: 1 for action in expected}),
                "Unexpected audit event counts",
            )

            passed("Exactly seven committed audit events")

            by_action = {row.action: row for row in events}

            for row in events:
                require(
                    row.business_id == business_id
                    and row.actor_id == actor_id
                    and row.created_at is not None,
                    "Incorrect audit attribution or timestamp",
                )

                expected_target = (
                    category_id
                    if row.action.startswith("supplier_category.")
                    else supplier_id
                )

                require(
                    row.target_id == expected_target,
                    "Incorrect audit target",
                )

            passed("Actor, tenant, target and timestamp verified")

            expected_details = {
                "supplier.created": {
                    "supplier_code": supplier_code,
                    "version": 1,
                    "status": "active",
                    "category_id": str(category_id),
                },
                "supplier.updated": {
                    "changed_fields": ["notes", "phone"],
                    "previous_version": 1,
                    "version": 2,
                },
                "supplier.archived": {
                    "previous_status": "active",
                    "status": "archived",
                    "previous_version": 2,
                    "version": 3,
                },
                "supplier.reactivated": {
                    "previous_status": "archived",
                    "status": "active",
                    "previous_version": 3,
                    "version": 4,
                },
                "supplier_category.created": {
                    "status": "active",
                    "version": 1,
                },
                "supplier_category.updated": {
                    "changed_fields": ["name"],
                    "previous_version": 1,
                    "version": 2,
                },
                "supplier_category.archived": {
                    "previous_status": "active",
                    "status": "archived",
                    "previous_version": 2,
                    "version": 3,
                },
            }

            for action, details in expected_details.items():
                require(
                    by_action[action].details == details,
                    f"Unexpected audit details: {action}",
                )

            passed("Exact audit metadata and sensitive data exclusion")

            supplier_rows = conn.execute(text("""
                SELECT id, supplier_code, status,
                       version, category_id
                FROM public.suppliers
                WHERE business_id = :business
            """), {"business": business_id}).all()

            require(
                len(supplier_rows) == 1
                and tuple(map(str, supplier_rows[0])) == tuple(map(str, (
                    supplier_id, supplier_code,
                    "active", 4, category_id
                ))),
                "Unexpected final supplier state",
            )

            passed("Final supplier identity and lifecycle verified")

            category_rows = conn.execute(text("""
                SELECT id, status, version
                FROM public.supplier_categories
                WHERE business_id = :business
            """), {"business": business_id}).all()

            require(
                len(category_rows) == 1
                and tuple(map(str, category_rows[0])) == tuple(map(str, (
                    category_id, "archived", 3
                ))),
                "Unexpected final category state",
            )

            passed("Final category lifecycle verified")

            requests = conn.execute(text("""
                SELECT operation, request_key, actor_id
                FROM public.master_data_requests
                WHERE business_id = :business
            """), {"business": business_id}).all()

            require(
                {tuple(row) for row in requests} == {
                    ("supplier_create", supplier_key, actor_id),
                    ("supplier_category_create", category_key, actor_id),
                }
                and len(requests) == 2,
                "Unexpected idempotency records",
            )

            passed("Exactly two idempotency records")

            counter = conn.execute(text("""
                SELECT last_value
                FROM public.supplier_code_counters
                WHERE business_id = :business
            """), {"business": business_id}).scalar_one()

            require(
                counter == 1 and supplier_code == "SUP-000001",
                "Unexpected supplier counter",
            )

            passed("Supplier counter and replay integrity")

            conn.rollback()


    try:
        run()
        lines.append("\nFINAL RESULT: PASS")

    except Exception as error:
        lines.append(f"\nFAILED PHASE: {phase}")
        lines.append(f"ERROR TYPE: {type(error).__name__}")

        original = getattr(error, "orig", None)
        sqlstate = getattr(original, "sqlstate", None)

        if sqlstate:
            lines.append(f"SQLSTATE: {sqlstate}")
            diagnostic = getattr(original, "diag", None)
            primary = getattr(diagnostic, "message_primary", None)
            if primary:
                lines.append("DATABASE MESSAGE: withheld")

        if isinstance(error, RuntimeError):
            lines.append("ERROR: " + safe_error(error))

        lines.append("FINAL RESULT: FAIL")
        lines.append(
            "Previously committed fixtures may remain. "
            "Do not rerun automatically."
        )
        raise SystemExit(1)

    finally:
        for engine in engines:
            engine.dispose()

        write_report(report, "\n".join(lines))

        print(f"Report created at: {report}")


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
