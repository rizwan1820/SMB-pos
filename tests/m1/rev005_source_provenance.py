"""Source provenance for explicit REV-005 verification."""

import hashlib
import subprocess
from pathlib import Path


def capture_source_provenance():
    root = Path(__file__).resolve().parents[2]

    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=root
        ).decode("utf-8").strip()

    lines = [
        "=== SOURCE PROVENANCE ===",
        "Git HEAD: " + git("rev-parse", "HEAD"),
        "Python source SHA256 manifest:",
    ]

    paths = set()

    for directory in ("app", "migrations", "tests/m1"):
        paths.update((root / directory).rglob("*.py"))

    paths.add(root / "requirements.txt")

    for path in sorted(paths):
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            lines.append(
                f"{digest}  {path.relative_to(root).as_posix()}"
            )

    lines.append("=== END SOURCE PROVENANCE ===")
    return lines
