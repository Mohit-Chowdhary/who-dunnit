"""Fails if code reaches inside another module instead of using its interface."""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FASTAPI_ALLOWED = {"web", "main"}


def imported_names(tree: ast.AST, package: list[str]) -> list[tuple[int, str]]:
    """Every imported path with its line number. `from a import b` gives both a and a.b."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            parent = package[: len(package) - node.level + 1] if node.level else []
            base = ".".join([*parent, *([node.module] if node.module else [])])
            found.append((node.lineno, base))
            found += [(node.lineno, f"{base}.{alias.name}") for alias in node.names]
    return found


def problems_in(file: Path, root: Path) -> list[str]:
    relative = file.relative_to(root)
    parts = relative.parts
    in_sandbox_service = parts[0] == "sandbox"
    in_app = parts[:2] == ("backend", "app")
    owner = Path(parts[2]).stem if in_app else None

    app_modules = {p.name for p in (root / "backend" / "app").iterdir() if p.is_dir()}
    package = list(parts[1:-1]) if in_app else list(parts[:-1])
    tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))

    problems = []
    for line, name in imported_names(tree, package):
        path = name.split(".")
        where = f"{relative.as_posix()}:{line}"

        if in_sandbox_service and path[0] == "app":
            problems.append(f"{where} the sandbox service must not import the game server")
        elif in_app and path[0] == "sandbox":
            problems.append(f"{where} use app.sandbox, not the sandbox service")
        elif in_app and path[0] in {"fastapi", "starlette"} and owner not in FASTAPI_ALLOWED:
            problems.append(f"{where} only web may use FastAPI")
        elif path[0] == "app" and len(path) > 2 and path[1] in app_modules and path[1] != owner:
            target = root / "backend" / "app" / Path(*path[1:])
            if target.is_dir() or target.with_suffix(".py").is_file():
                problems.append(f"{where} import from app.{path[1]}, not {name}")
    return sorted(set(problems))


def find_problems(root: Path) -> list[str]:
    files = [*(root / "backend").rglob("*.py"), *(root / "sandbox").rglob("*.py")]
    return [problem for file in sorted(files) for problem in problems_in(file, root)]


if __name__ == "__main__":
    problems = find_problems(ROOT)
    print("\n".join(problems) or "Modules only use each other's interfaces")
    sys.exit(1 if problems else 0)
