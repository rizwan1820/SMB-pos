"""Compare the actor/dashboard DB stages only, on existing synthetic tenant B, read-only."""
from math import ceil
from statistics import median
from time import perf_counter

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main():
    raw = load_test_settings()["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    from app.auth.actor import resolve_actor
    from app.database.tenant_context import bind_verified_actor
    from app.schemas.report import ReportRange
    from app.services.report_service import dashboard_in_transaction

    user, _, business, _ = ACCOUNTS[1]
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"), pool_pre_ping=True,
                           pool_size=1, max_overflow=0, hide_parameters=True,
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    event.listen(engine, "connect", lambda conn, _: setattr(conn, "read_only", True))
    counts = []
    event.listen(engine, "checkout", lambda *_: counts.append("checkout"))
    event.listen(engine, "before_cursor_execute", lambda *_: counts.append("sql"))

    def sample(mode):
        counts.clear()
        start = perf_counter()
        for report in ([False, True] if mode == "before" else [True]):
            with Session(engine) as db:
                bind_verified_actor(db, user)
                actor = resolve_actor(db, user)
                if actor.business_id != business or actor.is_platform_admin:
                    raise RuntimeError("Fixture mismatch")
                if report:
                    data = dashboard_in_transaction(db, ReportRange.today, None, None, actor)
        return (perf_counter() - start) * 1000, data, (counts.count("checkout"), counts.count("sql"))

    try:
        with engine.connect() as conn:
            if conn.exec_driver_sql("SHOW transaction_read_only").scalar_one() != "on":
                raise RuntimeError("Read-only connection required")
        modes = ("before", "after")
        warm = {mode: [] for mode in modes}
        budgets = {mode: set() for mode in modes}
        for mode in modes:
            engine.dispose()
            elapsed, _, budget = sample(mode)
            print(mode, "first connection ms", round(elapsed), flush=True)
            budgets[mode].add(budget)
        for n in range(10):
            pair = []
            for mode in modes[::1 if n % 2 == 0 else -1]:
                elapsed, data, budget = sample(mode)
                warm[mode].append(elapsed)
                budgets[mode].add(budget)
                pair.append(data)
            if pair[0] != pair[1]:
                raise RuntimeError("Dashboard changed within matched pair")
        for mode in modes:
            times = warm[mode]
            print(mode, "warm p50/p95 ms", round(median(times)), round(sorted(times)[ceil(.95 * len(times))-1]),
                  "checkout/sql", sorted(budgets[mode]))
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"BLOCKED: {type(exc).__name__}") from None
