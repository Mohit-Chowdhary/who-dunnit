"""The imposter's early twists and secret edit, and who may ask imwong and when."""

import base64
from typing import Any

import pytest
from app.errors import ErrorCode, GameError
from app.match import AskImwong, SecretEdit, TaskEdit, ViewTarget
from pycrdt import Doc, Text
from tests.match_table import Table

pytestmark = pytest.mark.usefixtures("quick_creation")

CODE = "def f():\n    # é and \N{PILE OF POO}\n    return 1\n\n    return 2"


def browser(table: Table, player: str) -> "Doc[Text]":
    """A new page that has just loaded this player's code."""
    view = table.match.view(player)
    assert view.task
    doc: Doc[Text] = Doc()
    doc.apply_update(base64.b64decode(view.task.code))
    return doc


def text_of(doc: "Doc[Text]") -> str:
    return str(doc.get("code", type=Text))


def save(table: Table, player: str, doc: "Doc[Text]", before: bytes) -> None:
    edit = {"update": base64.b64encode(doc.get_update(before)), "task": table.task_of(player)}
    table.match.handle(player, TaskEdit.model_validate({"type": "task_edit", **edit}))


def write(table: Table, player: str) -> None:
    doc = browser(table, player)
    before = doc.get_state()
    text = doc.get("code", type=Text)
    text.clear()
    text += CODE
    save(table, player, doc, before)


def sabotage(table: Table, target: str, player: str = "", **changes: Any) -> None:
    edit = {"line": 3, "old_text": "    return 1", "new_text": "    return 3"} | changes
    action = SecretEdit.model_validate({"type": "secret_edit", "target": target, **edit})
    table.match.handle(player or table.imposter, action)


def look_at(table: Table, target: str, player: str = "") -> None:
    table.match.handle(player or table.imposter, ViewTarget(type="view_target", target=target))


def in_round_3() -> tuple[Table, str]:
    """A match where the imposter can use the secret edit, and a victim who wrote `CODE`."""
    table = Table()
    table.go_to("round_3")
    write(table, table.civilians[0])
    return table, table.civilians[0]


# The next twist


def test_only_the_imposter_sees_their_next_twist_one_round_early() -> None:
    table = Table()
    content = table.content.task(table.task_of(table.imposter))
    expected = {
        **{"briefing": None, "round_1": 1, "standup_1": 1, "round_2": 2, "standup_2": 2},
        **{"round_3": None, "final_standup": None, "results": None},
    }
    for phase, twist in expected.items():
        table.go_to(phase)
        rule = None if twist is None else content.requirements(3)[twist]
        assert table.match.view(table.imposter).next_twist == rule
        assert all(table.match.view(p).next_twist is None for p in table.civilians)
    peeks = [m for m in table.sent[table.imposter] if m["type"] == "twist_peek"]
    assert peeks == [
        {"type": "twist_peek", "task": content.name, "rule": rule}
        for rule in content.requirements(3)[1:3]
    ]
    for player in table.civilians:
        types = {m["type"] for m in table.sent[player]}
        assert not types & {"twist_peek", "secret_edit_tools", "target_code"}


# The secret edit


def test_the_secret_edit_changes_one_line_and_tells_nobody() -> None:
    table, victim = in_round_3()
    doc = browser(table, victim)
    before = {player: len(table.sent[player]) for player in table.players}
    look_at(table, victim)
    assert table.last(table.imposter, "target_code") == {
        **{"type": "target_code", "player_id": victim},
        **{"task": table.task_of(victim), "code": CODE},
    }
    sabotage(table, victim)

    changed = CODE.replace("return 1", "return 3")
    assert text_of(browser(table, victim)) == changed
    heard = table.sent[victim][before[victim] :]
    assert [m["type"] for m in heard] == ["task_edit"]
    doc.apply_update(base64.b64decode(heard[0]["update"]))
    assert text_of(doc) == changed
    for player in table.civilians[1:]:
        assert len(table.sent[player]) == before[player]
    assert table.last(table.imposter, "secret_edit_tools")["until"] is None

    # Everyone finds out at the end
    table.go_to("results")
    for player in table.players:
        assert table.last(player, "game_over")["result"]["secret_edit"] == {
            **{"player_id": victim, "task": table.task_of(victim), "line": 3},
            **{"old_text": "    return 1", "new_text": "    return 3"},
        }


def test_the_secret_edit_keeps_what_the_victim_is_typing() -> None:
    """Their last letters are still on the way to the server when the edit lands."""
    table, victim = in_round_3()
    doc = browser(table, victim)
    before = doc.get_state()
    text = doc.get("code", type=Text)
    text += "\n# typed at the end"
    text.insert(0, "# typed at the start\n")
    sabotage(table, victim)
    save(table, victim, doc, before)
    doc.apply_update(base64.b64decode(table.last(victim, "task_edit")["update"]))

    expected = f"# typed at the start\n{CODE}\n# typed at the end".replace("return 1", "return 3")
    assert text_of(doc) == expected
    assert text_of(browser(table, victim)) == expected


def test_the_secret_edit_works_once() -> None:
    table, victim = in_round_3()
    sabotage(table, victim)
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        sabotage(table, victim, old_text="    return 3", new_text="x")
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        look_at(table, victim)
    assert table.match.view(table.imposter).secret_edit_until is None


def test_a_refused_secret_edit_changes_nothing_and_can_be_tried_again() -> None:
    table, victim = in_round_3()
    refusals: list[tuple[dict[str, Any], ErrorCode]] = [
        ({"old_text": "    return 2"}, ErrorCode.LINE_CHANGED),
        ({"old_text": "return 1"}, ErrorCode.LINE_CHANGED),
        ({"line": 5}, ErrorCode.LINE_CHANGED),
        ({"line": 0}, ErrorCode.LINE_CHANGED),
        ({"line": -3}, ErrorCode.LINE_CHANGED),
        ({"line": 10**9}, ErrorCode.LINE_CHANGED),
        ({"new_text": "x" * 81}, ErrorCode.BAD_INPUT),
        ({"new_text": "a\nb"}, ErrorCode.BAD_INPUT),
        ({"new_text": "a\rb"}, ErrorCode.BAD_INPUT),
        ({"new_text": "    return 1"}, ErrorCode.BAD_INPUT),
    ]
    for changes, error in refusals:
        with pytest.raises(GameError, match=error):
            sabotage(table, victim, **changes)
        assert text_of(browser(table, victim)) == CODE
    sabotage(table, victim, line=2, old_text=CODE.split("\n")[1], new_text="é" * 80)
    assert text_of(browser(table, victim)).split("\n")[1:3] == ["é" * 80, "    return 1"]


@pytest.mark.parametrize(
    ("line", "new"), [(1, ""), (1, "def g():"), (4, "    x = 1"), (5, "    return 9")]
)
def test_first_last_and_empty_lines_can_be_replaced(line: int, new: str) -> None:
    table, victim = in_round_3()
    lines = CODE.split("\n")
    sabotage(table, victim, line=line, old_text=lines[line - 1], new_text=new)
    lines[line - 1] = new
    assert text_of(browser(table, victim)) == "\n".join(lines)


def test_the_secret_edit_only_works_in_the_first_half_of_round_3() -> None:
    table = Table()
    victim = table.civilians[0]

    def is_refused() -> None:
        assert table.match.view(table.imposter).secret_edit_until is None
        with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
            look_at(table, victim)
        with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
            sabotage(table, victim)

    for phase in ("briefing", "round_1", "standup_1", "round_2", "standup_2"):
        table.go_to(phase)
        is_refused()
    table.go_to("round_3")
    write(table, victim)
    halfway = table.clock.now + 110
    assert table.match.view(table.imposter).secret_edit_until == halfway
    assert table.last(table.imposter, "secret_edit_tools")["until"] == halfway
    table.wait(109.9)
    look_at(table, victim)
    table.wait(0.1)
    is_refused()
    table.go_to("final_standup")
    is_refused()
    table.go_to("results")
    assert table.last("p1", "game_over")["result"]["secret_edit"] is None


def test_who_can_be_sabotaged_and_by_whom() -> None:
    table = Table()
    out, removed, victim, other = table.civilians[:4]
    table.go_to("standup_2")
    table.vote_out(out)
    table.match._ends_at = table.clock.now + 1000
    table.match._halfway_at = table.clock.now + 500
    write(table, victim)
    table.remove(removed)
    for target in (out, removed, table.imposter, "p99", ""):
        with pytest.raises(GameError, match=ErrorCode.BAD_INPUT):
            look_at(table, target)
        with pytest.raises(GameError, match=ErrorCode.BAD_INPUT):
            sabotage(table, target)
    for player in (other, out):
        with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
            look_at(table, victim, player)
        with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
            sabotage(table, victim, player)
    sabotage(table, victim)


def test_an_imposter_who_was_voted_out_loses_the_secret_edit() -> None:
    table = Table()
    table.go_to("standup_2")
    table.vote_out(table.imposter)
    assert table.match.phase == "round_3"
    assert table.match.view(table.imposter).secret_edit_until is None
    assert "secret_edit_tools" not in [m["type"] for m in table.sent[table.imposter]]
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        sabotage(table, table.civilians[0])


# imwong


def ask(table: Table, player: str, owner: str = "") -> None:
    task = table.task_of(owner or player)
    table.match.handle(player, AskImwong(type="ask_imwong", task=task))


def is_refused(table: Table, player: str, owner: str = "") -> None:
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        ask(table, player, owner)


def test_imwong_unlocks_halfway_through_round_2() -> None:
    table = Table()
    for phase in ("briefing", "round_1", "standup_1", "round_2"):
        table.go_to(phase)
        is_refused(table, "p1")
    table.wait(104.9)
    is_refused(table, "p1")
    view = table.match.view("p1").imwong
    assert (view.unlocked, view.can_ask) == (False, False)
    assert "imwong_unlocked" not in [m["type"] for m in table.sent["p1"]]
    table.wait(0.1)
    for player in table.players:
        types = [m["type"] for m in table.sent[player]]
        assert types[-2:] == ["imwong_unlocked", "pm_message"]
        assert table.match.view(player).imwong.can_ask
    table.go_to("results")
    assert [m["type"] for m in table.sent["p1"]].count("imwong_unlocked") == 1


def test_everyone_gets_one_answer_in_each_allowed_phase() -> None:
    table = Table()
    out = table.civilians[0]
    table.go_to("round_2")
    table.wait(105)
    asked = 0
    for phase in ("round_2", "standup_2", "round_3", "final_standup", "repair", "results"):
        table.go_to(phase)
        if phase == "final_standup":
            table.vote(**{table.civilians[1]: out})
        for player in table.players:
            owner = out if phase == "repair" else player
            if phase not in ("round_2", "round_3", "repair") or (phase, player) == ("repair", out):
                assert not table.match.view(player).imwong.can_ask
                is_refused(table, player, owner)
                continue
            ask(table, player, owner)
            given = table.last(player, "imwong_answer")["answer"]
            assert given["task"] == table.task_of(owner)
            view = table.match.view(player).model_dump()["imwong"]
            assert view == {"unlocked": True, "can_ask": False, "answer": given}
            with pytest.raises(GameError, match="already answered"):
                ask(table, player, owner)
            asked += 1
    answers = [m for p in table.players for m in table.sent[p] if m["type"] == "imwong_answer"]
    assert len(answers) == asked == 6 + 6 + 5


def test_imwong_only_helps_with_tasks_you_can_edit() -> None:
    table = Table()
    table.go_to("round_2")
    table.wait(105)
    is_refused(table, "p1", "p2")
    ask(table, "p1")  # Being refused didn't use it up
