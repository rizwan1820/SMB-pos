"""Apply one existing Alembic revision per guarded process in SMB-POS-TEST."""

import ast
import os
import subprocess
import sys
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection


ROOT = Path(__file__).resolve().parents[2]
HEAD = "8f1e2d3c4b5a"


def expected_objects(path: Path) -> list[tuple[str, str, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    upgrade = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "upgrade")
    result = []
    for node in ast.walk(upgrade):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if not isinstance(node.func.value, ast.Name) or node.func.value.id != "op":
            continue
        name = node.func.attr
        if name in {"create_table", "create_index", "create_foreign_key"} and node.args:
            if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                result.append((name, node.args[0].value, ""))
        elif name == "add_column" and len(node.args) >= 2:
            table, column = node.args[:2]
            if (isinstance(table, ast.Constant) and isinstance(table.value, str)
                    and isinstance(column, ast.Call) and column.args
                    and isinstance(column.args[0], ast.Constant) and isinstance(column.args[0].value, str)):
                result.append((name, table.value, column.args[0].value))
    return result


def read_state(raw_url: str, objects: list[tuple[str, str, str]]) -> str | None:
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            exists = conn.execute(text("SELECT to_regclass('public.alembic_version') IS NOT NULL")).scalar_one()
            revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() if exists else None
            for kind, name, column in objects:
                if kind == "add_column":
                    found = conn.execute(text("""SELECT EXISTS (SELECT 1 FROM information_schema.columns
                        WHERE table_schema='public' AND table_name=:table AND column_name=:column)"""),
                        {"table": name, "column": column}).scalar_one()
                elif kind == "create_foreign_key":
                    found = conn.execute(text("SELECT EXISTS (SELECT 1 FROM pg_constraint WHERE conname=:name)"),
                                         {"name": name}).scalar_one()
                else:
                    found = conn.execute(text("SELECT to_regclass(:name) IS NOT NULL"),
                                         {"name": f"public.{name}"}).scalar_one()
                if not found:
                    raise M0GuardError(f"Expected {kind} object missing after migration: {name}")
            conn.rollback()
            return revision
    finally:
        engine.dispose()


def main() -> int:
    settings = load_test_settings()
    raw_url = settings["M0_TEST_DATABASE_URL"]
    script = ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini")))
    revisions = list(reversed(list(script.iterate_revisions(HEAD, "base"))))
    if len(revisions) != 20 or revisions[-1].revision != HEAD:
        raise M0GuardError("Inspected migration graph changed")
    current = read_state(raw_url, [])
    known = [None] + [item.revision for item in revisions]
    if current not in known:
        raise M0GuardError("Unexpected current migration revision")
    print(f"START: {current or 'base'}, {len(revisions)} existing revisions", flush=True)
    for item in revisions[known.index(current):]:
        # One process, guarded connection and transaction per revision. Stop on any failure.
        env = os.environ.copy()
        env["M0_TEST_MODE"] = "1"
        try:
            completed = subprocess.run([sys.executable, "-m", "alembic", "upgrade", item.revision],
                                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            print(f"STOP {item.revision}: process timed out; state uncertain", flush=True)
            return 1
        if completed.returncode:
            print(f"STOP {item.revision}: Alembic exit {completed.returncode}; state requires read-only inspection", flush=True)
            return 1
        objects = expected_objects(Path(item.path))
        recorded = read_state(raw_url, objects)
        if recorded != item.revision:
            print(f"STOP {item.revision}: recorded revision mismatch", flush=True)
            return 1
        print(f"PASS {item.revision}: recorded revision and {len(objects)} schema objects verified", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
