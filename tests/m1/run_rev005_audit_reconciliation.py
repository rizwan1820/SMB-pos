from tests.m1.rev005_runner_safety import secure_password, new_report_path, write_report
"""Read-only reconciliation of the already approved REV-005 audit fixture.

Run manually from the repository root. Never imports the committing runner or
application connection settings. No environment files, credentials in arguments,
DDL, DML, role changes, migration execution, or runtime permission changes.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import subprocess
import sys
import warnings

import psycopg

ROOT = Path(__file__).resolve().parents[2]
REPORT = Path("C:/Users/rizwan/Desktop/REV-005/REV-005-audit-reconciliation-verified.txt")
DATABASE = "smb_pos_rev005_fresh"
ROLE = "smb_pos_m0_migrator"
HEAD = "34e5ab9c7d21"
BUSINESS = "a20ee03d-4d4f-49f9-8e35-234d1c419dda"
ACTOR = "ad040457-2e78-495d-97df-5255e39929b5"
SUPPLIER = "e07a4e12-3b47-4789-be8e-cd096c4cc920"
CATEGORY = "6ef4be43-48c7-492b-add9-9039ec7cb3a2"
MARKER = "430c4016aad7"
KEYS = {
    "supplier_create": "7cb830db-85b2-4931-bc29-849df693733b",
    "supplier_category_create": "f33309d8-1473-47b0-949d-6f8801ddbc02",
}
DETAILS = {
    "supplier.created": {"supplier_code": "SUP-000001", "version": 1,
                         "status": "active", "category_id": CATEGORY},
    "supplier.updated": {"changed_fields": ["notes", "phone"], "previous_version": 1, "version": 2},
    "supplier.archived": {"previous_status": "active", "status": "archived", "previous_version": 2, "version": 3},
    "supplier.reactivated": {"previous_status": "archived", "status": "active", "previous_version": 3, "version": 4},
    "supplier_category.created": {"status": "active", "version": 1},
    "supplier_category.updated": {"changed_fields": ["name"], "previous_version": 1, "version": 2},
    "supplier_category.archived": {"previous_status": "active", "status": "archived", "previous_version": 2, "version": 3},
}


class ReconciliationFailure(Exception):
    """Only fixed, non-sensitive assertion descriptions reach the report."""


def require(condition, description, lines):
    lines.append(("PASS: " if condition else "FAIL: ") + description)
    if not condition:
        raise ReconciliationFailure(description)


def stamp(value):
    if not isinstance(value, str):
        raise ReconciliationFailure("Missing result timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ReconciliationFailure("Naive result timestamp")
    return result


def expected_fingerprints(operation):
    # Exact synthetic registration payloads from the approved integration runner,
    # including SupplierCreate defaults. The key is that runner's public test key,
    # never a credential loaded from an application environment.
    payload = {"name": f"Synthetic Hardware {MARKER}"}
    if operation == "supplier_create":
        payload = dict.fromkeys([
            "category_id", "contact_person", "phone", "alternative_phone", "email",
            "address", "cnic", "ntn", "strn", "city", "province", "country",
            "postcode", "tax_registration_status", "payment_terms", "notes",
        ])
        payload.update(name=f"Synthetic Supplier {MARKER}", category_id=CATEGORY,
                       phone="03001234567", email="synthetic@example.com", cnic="0012345678901",
                       ntn="0012345", strn="0098765", address="Synthetic private address", country="PK")
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, allow_nan=False).encode("utf-8")
    # Both formats are supported by the existing durable registration contract.
    return {hmac.new(bytes.fromhex("66" * 32), canonical, hashlib.sha256).hexdigest(),
            hashlib.sha256(canonical).hexdigest()}


def verify_results(rows, category_created, lines):
    require(len(rows) == 2 and Counter(row[0] for row in rows) == Counter({key: 1 for key in KEYS}),
            "Exactly two registration idempotency records", lines)
    for operation, key, actor, fingerprint, result, created in rows:
        require(str(key) == KEYS[operation] and str(actor) == ACTOR,
                f"{operation}: exact key and actor", lines)
        require(isinstance(fingerprint, str) and re.fullmatch(r"[0-9a-f]{64}", fingerprint) is not None
                and fingerprint in expected_fingerprints(operation)
                and created is not None and created.tzinfo is not None,
                f"{operation}: exact synthetic request fingerprint and aware timestamp", lines)
        require(isinstance(result, dict), f"{operation}: completed durable result", lines)
        if operation == "supplier_create":
            expected = {"id": SUPPLIER, "supplier_code": "SUP-000001",
                        "status": "active", "version": 1, "warnings": []}
            require(result == expected, "Supplier original registration result, not current version", lines)
        else:
            require(set(result) == {"id", "name", "status", "version", "created_at", "updated_at"}
                    and result["id"] == CATEGORY
                    and result["name"] == f"Synthetic Hardware {MARKER}"
                    and result["status"] == "active" and result["version"] == 1,
                    "Category original registration result, not current archived state", lines)
            require(stamp(result["created_at"]) == category_created
                    and stamp(result["updated_at"]) == category_created,
                    "Category registration result timestamps match original creation", lines)


def reconcile(conn, lines):
    identity = conn.execute("""
        SELECT current_database(), current_user, session_user,
               host(inet_server_addr()), inet_server_port(),
               current_setting('server_version_num')::integer,
               current_setting('transaction_read_only'),
               current_setting('transaction_isolation'),
               rolsuper, rolbypassrls, rolcreatedb, rolcreaterole, rolreplication
        FROM pg_roles WHERE rolname=current_user
    """).fetchone()
    require(identity is not None and identity[:5] ==
            (DATABASE, ROLE, ROLE, "127.0.0.1", 55433)
            and identity[5] // 10000 == 17 and identity[6:8] == ("on", "repeatable read")
            and not any(identity[8:]),
            "Pinned local PostgreSQL 17 identity, restricted migrator, read-only repeatable-read transaction", lines)
    require(conn.execute("SELECT version_num FROM public.alembic_version").fetchall() == [(HEAD,)],
            "Exact migration head 34e5ab9c7d21", lines)
    require(conn.execute("""SELECT pg_get_userbyid(datdba) FROM pg_database
        WHERE datname=current_database()""").fetchone() == (ROLE,),
        "Expected local database owner", lines)
    # Transaction-local fixture context only; RLS remains enabled, never bypassed.
    conn.execute("SELECT set_config('app.actor_id', %s, true), set_config('app.business_id', %s, true)",
                 (ACTOR, BUSINESS))
    require(conn.execute("SELECT name, status FROM public.businesses WHERE id=%s", (BUSINESS,)).fetchall()
            == [(f"Synthetic REV005 Audit {MARKER}", "active")], "Exact approved synthetic business", lines)
    profile = conn.execute("""SELECT p.business_id, p.status, p.is_platform_admin,
            r.business_id, r.name, r.is_owner FROM public.profiles p
            JOIN public.roles r ON r.id=p.role_id AND r.business_id=p.business_id
            WHERE p.id=%s AND p.business_id=%s""", (ACTOR, BUSINESS)).fetchall()
    require(len(profile) == 1 and tuple(map(str, profile[0])) ==
            (BUSINESS, "active", "False", BUSINESS, "Owner", "True"),
            "Exact actor and tenant-consistent active owner relationship", lines)
    supplier_rows = conn.execute("""SELECT id, supplier_code, status, version, category_id
        FROM public.suppliers WHERE business_id=%s""", (BUSINESS,)).fetchall()
    require(len(supplier_rows) == 1 and tuple(map(str, supplier_rows[0])) ==
            (SUPPLIER, "SUP-000001", "active", "4", CATEGORY),
            "One supplier, original UUID/code, active version 4, preserved category", lines)
    categories = conn.execute("""SELECT id, status, version, name, created_at, updated_at
        FROM public.supplier_categories WHERE business_id=%s""", (BUSINESS,)).fetchall()
    require(len(categories) == 1 and tuple(map(str, categories[0][:4])) ==
            (CATEGORY, "archived", "3", f"Synthetic Electrical {MARKER}"),
            "One category, original UUID, archived version 3 and updated name", lines)
    require(categories[0][4].tzinfo is not None and categories[0][5] >= categories[0][4],
            "Category lifecycle timestamps", lines)
    events = conn.execute("""SELECT business_id, actor_id, action, target_id, details, created_at
        FROM public.admin_audit_events WHERE business_id=%s""", (BUSINESS,)).fetchall()
    require(Counter(row[2] for row in events) == Counter({key: 1 for key in DETAILS}),
            "Exactly one of each of the seven audit events", lines)
    for business, actor, action, target, details, created in events:
        expected_target = CATEGORY if action.startswith("supplier_category.") else SUPPLIER
        require(str(business) == BUSINESS and str(actor) == ACTOR and str(target) == expected_target
                and created is not None and created.tzinfo is not None,
                f"{action}: exact tenant, actor, target and aware timestamp", lines)
        require(details == DETAILS[action], f"{action}: exact metadata, no sensitive-value extras", lines)
    requests = conn.execute("""SELECT operation, request_key, actor_id, fingerprint, result, created_at
        FROM public.master_data_requests WHERE business_id=%s""", (BUSINESS,)).fetchall()
    verify_results(requests, categories[0][4], lines)
    require(conn.execute("SELECT last_value FROM public.supplier_code_counters WHERE business_id=%s",
                         (BUSINESS,)).fetchall() == [(1,)],
            "Counter remains exactly 1; registration replay allocated no additional code", lines)
    require(conn.execute("SHOW transaction_read_only").fetchone() == ("on",),
            "Read-only enforcement retained through final assertion", lines)


def source_identity(lines):
    lines.append("UTC: " + datetime.now(timezone.utc).isoformat())
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()
    lines.append("Git HEAD: " + head + " (working tree source hashes below)")
    files = [Path(__file__), ROOT / "tests/m1/run_rev005_audit_integration.py",
             ROOT / "app/schemas/supplier.py",
             ROOT / "app/services/supplier_service.py", ROOT / "app/services/supplier_category_service.py",
             ROOT / "app/services/master_data_request_service.py", ROOT / "app/auth/admin_policy.py",
             REPORT.parent / "REV-005-final-audit-integration.txt",
             REPORT.parent / "REV-005-audit-final-reconciliation.txt"]
    for path in files:
        lines.append(f"SHA256 {path.name}: {hashlib.sha256(path.read_bytes()).hexdigest()}")
    lines.append(f"Fixture business: {BUSINESS}; database: {DATABASE}; 127.0.0.1:55433")
    lines.append("Original committing FAIL report preserved. This runner only reconciles existing state.")


def main():
    output_path = new_report_path(REPORT)
    lines = ["REV-005 assertion-based read-only audit reconciliation"]
    exit_code = 1
    conn = None
    try:
        source_identity(lines)
        require(sys.stdin.isatty(), "Interactive terminal required; no piped credentials", lines)
        require(input(f"Type {DATABASE} to verify the isolated local target: ").strip() == DATABASE,
                "Operator confirmed exact local database identity", lines)
        # getpass must fail rather than fall back to visible credential input.
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            password = secure_password(f"{ROLE} password (local only): ")
        require(bool(password), "Nonempty interactive credentials supplied", lines)
        conn = psycopg.connect(host="127.0.0.1", hostaddr="127.0.0.1", port=55433, dbname=DATABASE,
                               user=ROLE, password=password, sslmode="disable", connect_timeout=5,
                               autocommit=True,
                               options="-c default_transaction_read_only=on -c statement_timeout=15000 -c lock_timeout=3000 -c row_security=on")
        del password
        conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
        reconcile(conn, lines)
        conn.rollback()
        lines.append("PASS: Read-only transaction rolled back; no database writes")
        exit_code = 0
    except (Exception, KeyboardInterrupt) as error:
        # Do not include driver messages, queries, results or credentials.
        lines.append("FAIL: " + (str(error) if isinstance(error, ReconciliationFailure)
                                  else type(error).__name__))
    finally:
        if conn is not None:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                exit_code = 1
                lines.append("FAIL: Connection cleanup")
        lines.extend(["FINAL RESULT: " + ("PASS" if exit_code == 0 else "FAIL"),
                      f"Process exit status: {exit_code}"])
        write_report(output_path, "\n".join(lines) + "\n")
    print(str(output_path))
    return exit_code


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
