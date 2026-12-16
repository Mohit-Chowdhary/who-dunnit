"""Runs every backend and sandbox check: python tools/check.py"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON_FOLDERS = ["backend", "sandbox", "tools"]

CHECKS: dict[str, list[str]] = {
    "Formatting": ["-m", "ruff", "format", "--check", *PYTHON_FOLDERS],
    "Linting": ["-m", "ruff", "check", *PYTHON_FOLDERS],
    "Types": ["-m", "mypy", *PYTHON_FOLDERS],
    "Module imports": ["-m", "tools.check_imports"],
    "Contract": ["-m", "tools.contract", "--check"],
    "Tests": ["-m", "pytest", "-q"],
}


def main() -> int:
    failed = []
    for name, command in CHECKS.items():
        print(f"\n== {name}", flush=True)
        if subprocess.run([sys.executable, *command], cwd=ROOT).returncode != 0:
            failed.append(name)

    print(f"\nFAILED: {', '.join(failed)}" if failed else "\nAll checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
