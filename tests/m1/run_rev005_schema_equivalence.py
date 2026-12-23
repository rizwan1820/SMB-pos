"""Explicit owner-run verification; importing performs no operations."""

def main():
    from tests.m1.rev005_recovery_helpers import SOURCE, CHECKS as checks, normalize_rows as normalize, tables
    from tests.m1.rev005_recovery_helpers import connect as connect_target
    from tests.m1.rev005_runner_safety import secure_password
    TARGET = "smb_pos_rev005_upgrade"
    password = secure_password("Local PostgreSQL administrator password: ")
    def connect(database):
        return connect_target(database, password, target=TARGET)

    failed = False

    with connect(SOURCE) as fresh:
        with connect(TARGET) as upgrade:

            inventory = tables(fresh)
            if inventory == tables(upgrade) and len(inventory) == 36:
                print("PASS: Identical 36-table inventory")
            else:
                failed = True
                print("FAIL: Table inventory mismatch")

            for name, query in checks.items():
                left = normalize(name, fresh.execute(query).fetchall())
                right = normalize(name, upgrade.execute(query).fetchall())

                if left == right:
                    if name == "Runtime security restrictions":
                        if right != [(False,) * 7]:
                            failed = True
                            print("FAIL: Unsafe runtime privileges")
                            continue

                    print(f"PASS: {name}")
                else:
                    failed = True
                    print(f"FAIL: {name}")

                    left_set = {repr(row) for row in left}
                    right_set = {repr(row) for row in right}

                    print("FRESH ONLY count:", len(left_set - right_set))

                    print("UPGRADE ONLY count:", len(right_set - left_set))

            fresh.rollback()
            upgrade.rollback()

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    from tests.m1.rev005_runner_safety import run_cli
    raise SystemExit(run_cli(main))
