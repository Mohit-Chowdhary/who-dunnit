"""Writes the contract file: python -m tools.contract. Add --check to only compare it."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "contract" / "openapi.json"


def generate() -> str:
    sys.path.insert(0, str(ROOT / "backend"))
    from app.web import build_contract

    return json.dumps(build_contract(), indent=2) + "\n"


def is_current(file: Path) -> bool:
    return file.is_file() and file.read_text(encoding="utf-8") == generate()


if __name__ == "__main__":
    if "--check" not in sys.argv:
        CONTRACT.write_text(generate(), encoding="utf-8", newline="\n")
        print(f"Wrote {CONTRACT.relative_to(ROOT)}")
    elif is_current(CONTRACT):
        print("The contract file is up to date")
    else:
        print("The contract file is out of date. Run: python -m tools.contract")
        sys.exit(1)
