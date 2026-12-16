from pathlib import Path

from tools.contract import CONTRACT, is_current


def test_changed_or_missing_contract_is_out_of_date(tmp_path: Path) -> None:
    file = tmp_path / "openapi.json"
    assert not is_current(file)

    current = CONTRACT.read_text(encoding="utf-8")
    file.write_text(current, encoding="utf-8")
    assert is_current(file)

    file.write_text(current.replace("ROOM_FULL", "ROOM_PACKED"), encoding="utf-8")
    assert not is_current(file)
