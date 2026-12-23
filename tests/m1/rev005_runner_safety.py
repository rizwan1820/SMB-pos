"""Import-safe input/report helpers for explicitly invoked verification runners."""
import getpass
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def secure_password(prompt):
    if not sys.stdin.isatty():
        raise RuntimeError("Interactive terminal required; piped credentials refused")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass(prompt)
    if not value:
        raise RuntimeError("Nonempty private credentials required")
    return value


def new_report_path(path):
    path = Path(path)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return path.with_name(f"{path.stem}-{stamp}-{uuid4().hex[:12]}{path.suffix}")


def write_report(path, content):
    # Exclusive creation is the final race-safe guard, even if a name collides.
    with Path(path).open("x", encoding="utf-8") as report:
        report.write(content)


def safe_error(error):
    # Driver messages may contain SQL parameters, credentials or fixture data.
    return type(error).__name__


def run_cli(operation):
    """Sanitize failures outside individual runner report/transaction blocks."""
    try:
        result = operation()
        return result if isinstance(result, int) else 0
    except (Exception, KeyboardInterrupt) as error:
        print("Verification failed: " + safe_error(error))
        return 1
