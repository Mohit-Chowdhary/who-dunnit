from pathlib import Path

import pytest

from tools.check_imports import find_problems


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for module in ("rooms", "match", "web"):
        folder = tmp_path / "backend" / "app" / module
        folder.mkdir(parents=True)
        (folder / "__init__.py").write_text("")
        (folder / "_private.py").write_text("")
    (tmp_path / "sandbox").mkdir()
    return tmp_path


@pytest.mark.parametrize(
    ("file", "code"),
    [
        ("backend/app/match/_a.py", "from app.rooms._private import x"),
        ("backend/app/match/_a.py", "from app.rooms import _private"),
        ("backend/app/match/_a.py", "import app.rooms._private"),
        ("backend/app/match/_a.py", "from ..rooms._private import x"),
        ("backend/app/match/_a.py", "from fastapi import FastAPI"),
        ("backend/app/match/_a.py", "import sandbox"),
        ("backend/tests/test_a.py", "from app.rooms._private import x"),
        ("sandbox/service.py", "from app.config import Config"),
    ],
)
def test_bad_imports_are_found(project: Path, file: str, code: str) -> None:
    (project / file).parent.mkdir(parents=True, exist_ok=True)
    (project / file).write_text(code)

    assert len(find_problems(project)) >= 1


@pytest.mark.parametrize(
    ("file", "code"),
    [
        ("backend/app/match/_a.py", "from app.rooms import Rooms"),
        ("backend/app/match/_a.py", "from app.match._private import x"),
        ("backend/app/match/_a.py", "from ._private import x"),
        ("backend/app/match/_a.py", "from app.config import Config"),
        ("backend/app/web/_a.py", "from fastapi import FastAPI"),
    ],
)
def test_good_imports_are_allowed(project: Path, file: str, code: str) -> None:
    (project / file).write_text(code)

    assert find_problems(project) == []
