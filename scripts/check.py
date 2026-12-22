"""One-command verification: compile, test, secret-scan, verify, demo."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = [
    [sys.executable, "-m", "compileall", "-q", "src", "scripts", "tests"],
    [sys.executable, "-m", "unittest", "discover", "tests", "-v"],
    [sys.executable, "scripts/secret_scan.py", "."],
    [sys.executable, "scripts/verify.py"],
    [sys.executable, "scripts/demo.py"],
]


def main() -> int:
    for step in STEPS:
        print("+", " ".join(step), flush=True)
        result = subprocess.run(step, cwd=ROOT, check=False)
        if result.returncode:
            print(f"FAILED ({result.returncode}): {' '.join(step)}")
            return result.returncode
    print("ALL CHECKS OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
