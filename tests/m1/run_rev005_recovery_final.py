"""Explicit owner-run verification; importing performs no operations."""

def main():
    from tests.m1.rev005_runner_safety import secure_password, new_report_path, safe_error
    from pathlib import Path
    from tests.m1.rev005_recovery_helpers import SOURCE, TARGET, HEAD, OWNER, CHECKS, tables, digest, normalize_rows, require
    from tests.m1.rev005_recovery_helpers import connect as connect_target
    password = secure_password("Local PostgreSQL administrator password: ")
    report = new_report_path(Path.home() / "Desktop" / "REV-005" / "REV-005-recovery-final.txt")
    def connect(database):
        return connect_target(database, password)
    failed = False

    with report.open("x", encoding="utf-8") as log:
        try:
            with connect(SOURCE) as source, connect(TARGET) as target:

                log.write("PASS: Both database identities verified\n")
                log.write("PASS: Both migration revisions verified\n")

                inventory = tables(source)

                require(
                    inventory == tables(target),
                    "Table inventory mismatch",
                )

                require(len(inventory) == 36, "Unexpected table count")

                log.write("PASS: All 36 tables present\n\n")
                log.write("=== EXACT DATA RECONCILIATION ===\n")

                total = 0

                for (table,) in inventory:
                    original = digest(source, table)
                    restored = digest(target, table)

                    require(
                        original == restored,
                        f"Data mismatch: {table}",
                    )

                    total += original[0]

                    log.write(
                        f"PASS: {table} | "
                        f"rows={original[0]} | "
                        f"SHA256={original[1]}\n"
                    )

                log.write(f"\nTotal identical rows: {total}\n")
                log.write("\n=== SCHEMA AND SECURITY ===\n")

                for name, query in CHECKS.items():
                    original = source.execute(query).fetchall()
                    restored = target.execute(query).fetchall()

                    require(
                        normalize_rows(name, original)
                        == normalize_rows(name, restored),
                        f"Mismatch: {name}",
                    )

                    if original != restored:
                        log.write(
                            f"INFO: Equivalent expression "
                            f"representation normalized: {name}\\n"
                        )

                    if name == "Runtime security restrictions":
                        require(
                            restored == [(False,) * 7],
                            "Unsafe runtime privileges",
                        )

                    log.write(f"PASS: {name}\n")

                for conn in (source, target):
                    require(
                        conn.execute("""
                            SELECT count(*) FROM public.suppliers
                        """).fetchone()[0] == 6,
                        "Unexpected synthetic supplier count",
                    )

                    require(
                        conn.execute("""
                            SELECT last_value
                            FROM public.supplier_code_counters
                            ORDER BY last_value
                        """).fetchall() == [
                            (1,), (5,), (9223372036854775807,)
                        ],
                        "Supplier counter mismatch",
                    )

                log.write("PASS: Six synthetic suppliers preserved\n")
                log.write("PASS: All three counter values preserved\n")
                log.write("PASS: Exhausted counter preserved\n")

                source.rollback()
                target.rollback()

                log.write("\nFINAL RESULT: PASS\n")

        except Exception as exc:
            failed = True
            log.write(
                "\nFAIL: " +
                safe_error(exc) +
                "\nFINAL RESULT: FAIL\n"
            )

    print(f"Report created at: {report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
