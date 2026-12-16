"""Owner-run C2.3/C3 entry point. Importing this module never connects.

Run with --confirm-local after review, with all other benchmark writers stopped.
Only synthetic acceptance fixtures are written; they are retained, never deleted.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from app.database.local_benchmark_guard import (
    HOST, PORT, DATABASE, MIGRATOR, RUNTIME, verify_local_connection,
)

BASE = "0a1b2c3d4e5f"
HEAD = "1b2c3d4e5f60"
ROOT = Path(__file__).resolve().parents[2]
BIN = Path(r"C:\Program Files\PostgreSQL\17\bin")
FORCED = {"posting_requests", "invoice_counters", "product_sku_counters"}


class VerificationStop(RuntimeError):
    """Safe diagnostic authored by this runner, never a driver error string."""


def require(condition, message):
    if not condition:
        raise VerificationStop(message)


def normalized_policy(value):
    return "".join(value.replace("::text", "").replace("(", "").replace(")", "").split())


def guard_environment():
    require(not sys.flags.optimize, "Python -O would disable scenario assertions")
    require(sys.stdin.isatty(), "Private interactive password input required")
    for key in ("M0_TEST_MODE", "M0_RUNNER_TEST_MODE"):
        require(os.getenv(key) not in ("1", "true"), "Conflicting database mode")
    require(not os.getenv("DATABASE_URL"), "Unset DATABASE_URL before running")
    require(not os.getenv("SUPABASE_ADMIN_KEY"), "Unset Supabase admin key before running")
    require(not any(os.getenv(key) for key in ("PGSERVICE", "PGSERVICEFILE", "PGOPTIONS")),
            "Unset libpq service/options overrides before running")
    os.environ["LOCAL_BENCHMARK_MODE"] = "1"


def make_engine(role, password):
    url = URL.create("postgresql+psycopg", username=role, password=password,
                     host=HOST, port=PORT, database=DATABASE)
    verify_local_connection(url.render_as_string(hide_password=False), role)
    return create_engine(url, hide_parameters=True, pool_size=4, max_overflow=0,
                         connect_args={"sslmode": "disable", "connect_timeout": 5,
                                       "application_name": "rev003-c3-" + role,
                                       "options": "-c lock_timeout=5000 -c statement_timeout=15000 -c idle_in_transaction_session_timeout=120000"})


def revision(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()


def preflight(migrator, runtime, expected):
    require(revision(migrator) == expected, "Unexpected revision; no automatic rerun or downgrade")
    with migrator.connect() as conn:
        require(conn.scalar(text("""SELECT count(*) FROM pg_stat_activity
            WHERE datname=current_database() AND backend_type='client backend'
            AND coalesce(application_name,'') NOT IN (:m,:r)"""),
            {"m": "rev003-c3-" + MIGRATOR, "r": "rev003-c3-" + RUNTIME}) == 0,
            "Close other benchmark clients before this exclusive verification run")
        rows = conn.execute(text("""SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
            pg_get_userbyid(c.relowner) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relkind='r'""")).all()
        require({row[0] for row in rows if row[2]} == FORCED, "Unexpected FORCE RLS table inventory")
        protected = {"products", "inventory_movements", *FORCED}
        require(all(row[1] and row[3] == MIGRATOR for row in rows if row[0] in protected)
                and protected <= {row[0] for row in rows}, "Protected table owner/RLS mismatch")
        require(conn.scalar(text("SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND NOT convalidated")) == 0,
                "Unvalidated constraints prevent complete backup proof")
        require(conn.scalar(text("SELECT indisunique FROM pg_index WHERE indexrelid='public.uq_inventory_single_opening'::regclass")),
                "Opening uniqueness missing")
        for table, policy in (("posting_requests", "posting_read"), ("invoice_counters", "counter_read"), ("product_sku_counters", "sku_counter_read")):
            policies = conn.execute(text("SELECT policyname,qual,permissive,roles::text FROM pg_policies WHERE schemaname='public' AND tablename=:t AND cmd IN ('SELECT','ALL')"), {"t": table}).all()
            tenant = "NULLIF(current_setting('app.business_id', true), '')::uuid"
            actor = "NULLIF(current_setting('app.actor_id', true), '')::uuid"
            expected_qual = f"business_id={tenant} AND " + (f"actor_id={actor}" if table == "posting_requests" else f"{actor} IS NOT NULL")
            require(len(policies) == 1 and policies[0][0] == policy
                    and normalized_policy(policies[0][1]) == normalized_policy(expected_qual)
                    and policies[0][2:] == ("PERMISSIVE", "{public}"), "Unexpected backup read policy")
        # Every actor-scoped posting must reference a real profile: required to
        # enumerate a complete backup without bypassing FORCE RLS.
        foreign_keys = conn.execute(text("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='public.posting_requests'::regclass AND contype='f' AND confrelid='public.profiles'::regclass")).scalars().all()
        require(any("business_id, actor_id" in value for value in foreign_keys), "Posting actor FK missing")
        for table in ("invoice_counters", "product_sku_counters"):
            require(conn.scalar(text("""SELECT count(*) FROM pg_constraint
                WHERE conrelid=CAST(:t AS regclass) AND contype='f'
                AND confrelid='public.businesses'::regclass
                AND pg_get_constraintdef(oid) LIKE 'FOREIGN KEY (business_id)%'"""),
                {"t": "public." + table}) == 1, "Counter tenant FK missing")
    with runtime.connect() as conn:
        require(not conn.scalar(text("""SELECT EXISTS (SELECT 1 FROM pg_roles
            WHERE (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole OR rolreplication
                   OR rolname IN ('pg_read_all_data','pg_write_all_data'))
            AND pg_has_role(current_user,oid,'MEMBER'))""")), "Unexpected privileged role membership")
        for table in protected:
            require(conn.scalar(text(f"SELECT count(*) FROM public.{table}")) == 0,
                    "Missing context exposes protected data")
        for table in ("inventory_movements", "posting_requests"):
            require(not conn.scalar(text("SELECT has_table_privilege(current_user,:table,'DELETE')"), {"table": "public." + table}),
                    "Runtime can delete history")
    if expected == HEAD:
        with migrator.connect() as conn:
            require(conn.scalar(text("SELECT NOT prosecdef FROM pg_proc WHERE oid='public.require_opening_snapshot()'::regprocedure")), "Invoker security required")
            require(conn.scalar(text("SELECT count(*) FROM pg_trigger WHERE tgrelid='public.inventory_movements'::regclass AND tgname='require_opening_snapshot_insert' AND tgenabled='O'")) == 1,
                    "Opening insert enforcement missing")


def history_digest(conn):
    """Full historical ledger snapshot, no row data printed or persisted."""
    conn.execute(text("SET LOCAL row_security = off"))
    digest = hashlib.sha256()
    count = unknown = 0
    for row in conn.execution_options(stream_results=True).execute(text(
        "SELECT row_to_json(m)::text, movement_type='opening' AND opening_unit_cost IS NULL AND effective_date IS NULL FROM public.inventory_movements m ORDER BY business_id,id"
    )):
        digest.update(row[0].encode())
        digest.update(b"\n")
        count += 1
        unknown += int(row[1])
    return {"count": count, "unknown_openings": unknown, "sha256": digest.hexdigest()}


def backup(migrator, directory):
    """Snapshot-consistent archive set, including FORCE RLS tables by scope.

    A plain owner pg_dump cannot read FORCE RLS tables. Do not disable RLS or
    grant bypass. The base archive excludes their data; per-scope archives
    enumerate every business/profile using existing validated foreign keys.
    """
    dump, restore = BIN / "pg_dump.exe", BIN / "pg_restore.exe"
    require(dump.is_file() and restore.is_file(), "PostgreSQL 17 archive tools missing")
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")
           and "DATABASE_URL" not in key and not key.startswith("LOCAL_BENCHMARK_")}
    env.update(PGHOST=HOST, PGPORT=str(PORT), PGDATABASE=DATABASE, PGUSER=MIGRATOR,
               PGPASSWORD=migrator.url.password, PGSSLMODE="disable", PGCONNECT_TIMEOUT="5")
    entries = []
    with migrator.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        conn.execute(text("SET LOCAL idle_in_transaction_session_timeout = '15min'"))
        snapshot = conn.scalar(text("SELECT pg_export_snapshot()"))
        history = history_digest(conn)
        require(history["unknown_openings"] > 0,
                "Historical null-snapshot fixture absent; stop before migration for fixture review")
        businesses = conn.execute(text("SELECT id FROM public.businesses ORDER BY id")).scalars().all()
        profiles = conn.execute(text("SELECT business_id,id FROM public.profiles ORDER BY business_id,id")).all()

        def archive(name, flags, scope=None, expected=None, table=None):
            output = directory / (name + ".dump")
            child_env = dict(env)
            if scope:
                business, actor = scope
                child_env["PGOPTIONS"] = f"-c app.business_id={business} -c app.actor_id={actor}"
            result = subprocess.run([str(dump), "--no-password", "--format=custom", "--lock-wait-timeout=5s",
                                     f"--snapshot={snapshot}", f"--file={output}", *flags],
                                    env=child_env, capture_output=True, timeout=180)
            require(result.returncode == 0, "Backup failed; migration has not run")
            listing = subprocess.run([str(restore), "--list", str(output)], capture_output=True, timeout=30)
            require(listing.returncode == 0 and output.stat().st_size > 100,
                    "Archive inspection failed")
            if table:
                require(f"TABLE DATA public {table}".encode() in listing.stdout, "Scoped archive table missing")
                data = subprocess.run([str(restore), "--data-only", "--file=-", str(output)], capture_output=True, timeout=60)
                require(data.returncode == 0 and data.stdout.count(f"INSERT INTO public.{table} ".encode()) == expected,
                        "Scoped archive row count mismatch")
            else:
                require(b"TABLE DATA public inventory_movements" in listing.stdout
                        and b"TABLE DATA public alembic_version" in listing.stdout, "Base archive incomplete")
            with output.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            entries.append({"file": output.name, "sha256": checksum,
                            "bytes": output.stat().st_size, "rows": expected})

        archive("base", [f"--exclude-table-data=public.{table}" for table in sorted(FORCED)])
        conn.execute(text("SET LOCAL row_security = on"))
        for table in ("invoice_counters", "product_sku_counters", "posting_requests"):
            scopes = profiles if table == "posting_requests" else [(business, uuid4()) for business in businesses]
            for index, (business, actor) in enumerate(scopes):
                conn.execute(text("SELECT set_config('app.business_id',:b,true), set_config('app.actor_id',:a,true)"),
                             {"b": str(business), "a": str(actor)})
                expected = conn.scalar(text(f"SELECT count(*) FROM public.{table}"))
                archive(f"{table}-{index:05}", ["--data-only", "--enable-row-security", "--inserts", f"--table=public.{table}"],
                        (business, actor), expected, table)
    manifest = {"base_revision": BASE, "history": history, "archives": entries,
                "restore_test": "NOT RUN; restore requires separately reviewed disposable target"}
    (directory / "backup-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    # Read back all hashes before allowing migration.
    for entry in entries:
        with (directory / entry["file"]).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"], "Backup checksum mismatch")
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-local", action="store_true", help="Confirm other benchmark writers are stopped and this reviewed local run is authorized")
    args = parser.parse_args()
    require(args.confirm_local, "Explicit --confirm-local required")
    guard_environment()
    engines = []
    report = {"status": "STARTED", "migration": "NOT RUN", "postgresql": "NOT RUN"}
    directory = ROOT / "tests/foundation/.m0-backups" / ("rev003-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8])
    directory.mkdir(parents=True, exist_ok=False)
    try:
        migrator = make_engine(MIGRATOR, getpass("Local migrator password (private): "))
        engines.append(migrator)
        runtime = make_engine(RUNTIME, getpass("Local runtime password (private): "))
        engines.append(runtime)
        preflight(migrator, runtime, BASE)
        print("PASS: exact local identity, roles, revision and protection preflight")
        before = backup(migrator, directory)
        print("PASS: snapshot-consistent archive set, SHA256 and archive inspection; restore NOT RUN")
        os.environ["LOCAL_BENCHMARK_MIGRATOR_URL"] = migrator.url.render_as_string(hide_password=False)
        os.environ["LOCAL_BENCHMARK_RUNTIME_URL"] = runtime.url.render_as_string(hide_password=False)
        from alembic import command
        from alembic.config import Config
        config = Config(str(ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(ROOT / "migrations"))
        report["migration"] = "ATTEMPTED; verify committed revision on failure"
        command.upgrade(config, HEAD)
        report["migration"] = HEAD
        preflight(migrator, runtime, HEAD)
        with migrator.connect() as conn:
            require(history_digest(conn) == before, "Historical ledger changed during migration")
        print("PASS: migration committed at", HEAD, "and historical ledger unchanged")
        from tests.m1.local_opening_scenarios import run
        report["acceptance"] = {}
        run(migrator, runtime, report["acceptance"])
        report.update(status="PASS", postgresql="PASS", scope="service/database only; HTTP/browser NOT RUN")
    except Exception as error:
        report.update(status="FAIL", failure_type=type(error).__name__)
        if isinstance(error, VerificationStop):
            report["reason"] = str(error)
            print("Safety check:", str(error))
        # Never print DBAPI messages, bound parameters, credentials or tracebacks.
        if engines:
            try:
                report["committed_revision"] = revision(engines[0])
            except Exception:
                report["committed_revision"] = "UNKNOWN: inspect manually before any rerun"
        print("STOP:", report["failure_type"], "committed revision:", report.get("committed_revision", "NOT CHECKED"))
        print("No automatic retry, downgrade or cleanup. Review the report and retained backup.")
        return 1
    finally:
        for engine in engines:
            engine.dispose()
        os.environ.pop("LOCAL_BENCHMARK_MIGRATOR_URL", None)
        os.environ.pop("LOCAL_BENCHMARK_RUNTIME_URL", None)
        (directory / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Report:", directory / "verification.json")
    print("PASS: local PostgreSQL verification; REV-003 owner acceptance remains pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
