"""Scripted players coding and being scored, on the real server. Some tests need Docker."""

import base64
import json
import time
from collections.abc import Iterator
from concurrent.futures import Future
from dataclasses import replace
from typing import Any

import pytest
from app.config import Config, MatchRules
from app.packs import CompanyName, MatchContent, create_match
from app.sandbox import Sandbox
from pycrdt import Array, Doc, Text
from tests.fake_sandbox import FakeSandbox, Job, all_zero, connected
from tests.perfect_code import perfect_code
from tests.scripted_players import (
    FakeClock,
    Message,
    ScriptedPlayer,
    fill_room,
    running_server,
    wait_until,
)

from sandbox.tests.running_service import SECRET, running_sandbox

Created = list[MatchContent]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def created(monkeypatch: pytest.MonkeyPatch) -> Created:
    """Every match the server creates, so tests know the hidden tests and players don't."""
    matches: Created = []

    def watched(company: CompanyName, players: int, seed: int, rules: MatchRules) -> MatchContent:
        matches.append(create_match(company, players, seed, rules))
        return matches[-1]

    monkeypatch.setattr("app.match._match.create_match", watched)
    return matches


@pytest.fixture
def fake() -> FakeSandbox:
    return FakeSandbox()


@pytest.fixture
def address(clock: FakeClock, fake: FakeSandbox, created: Created) -> Iterator[str]:
    """A server whose sandbox always answers 0."""
    with connected(fake) as sandbox, running_server(clock=clock, sandbox=sandbox) as address:
        yield address


@pytest.fixture(scope="module")
def sandbox_address() -> Iterator[str]:
    with running_sandbox() as address:
        yield address


@pytest.fixture
def real_address(clock: FakeClock, sandbox_address: str, created: Created) -> Iterator[str]:
    """A server with the real sandbox."""
    sandbox = Sandbox(Config().sandbox, url=sandbox_address, secret=SECRET)
    with running_server(clock=clock, sandbox=sandbox) as address:
        yield address


def start_round_1(address: str, clock: FakeClock, players: int = 4) -> list[ScriptedPlayer]:
    group = fill_room(address, players)
    group[0].post("/start")
    for player in group:
        assert player.wait_for("phase_changed")["phase"] == "briefing"
    clock.advance(20)
    for player in group:
        player.open_task(player.wait_for("your_task", patience=30)["task"])
    return group


def end_round(group: list[ScriptedPlayer], clock: FakeClock) -> dict[str, int]:
    """Let time run out. Returns each task's score, after checking everyone sees the same."""
    clock.advance(240)
    seen = [player.wait_for("standup_data", patience=40)["standup"]["scores"] for player in group]
    assert all(scores == seen[0] for scores in seen)
    assert all(score["total"] == 10 for score in seen[0])
    return {score["task"]: score["passed"] for score in seen[0]}


def normal_tests(content: MatchContent, task: str) -> int:
    return sum(test.kind == "normal" for test in content.task(task).tests)


def test_phases_roles_and_tasks_arrive_in_order(address: str, clock: FakeClock) -> None:
    group = fill_room(address, 4)
    group[0].post("/start")
    roles = [player.wait_for("your_role")["role"] for player in group]
    assert sorted(roles) == ["civilian"] * 3 + ["imposter"]

    for player, role in zip(group, roles, strict=True):
        again = ScriptedPlayer(address, token=player.token)
        match = again.connect()["match"]
        assert (match["phase"], match["ends_at"]) == ("briefing", clock.now + 20)
        assert (match["role"], match["task"], match["standup"]) == (role, None, None)
        player.socket = again.socket

    clock.advance(19.9)
    time.sleep(0.3)
    assert group[0].connect()["match"]["phase"] == "briefing"
    clock.advance(0.1)
    for player in group:
        changed = player.wait_for("phase_changed", patience=30)
        assert (changed["phase"], changed["ends_at"]) == ("round_1", clock.now + 240)
        task = player.wait_for("your_task")["task"]
        assert task["editable"]
        assert len(task["requirements"]) == 1
        assert len(task["tests"]) == 2
    assert group[1].connect()["room"]["phase"] == "round_1"


# With the real sandbox


@pytest.mark.parametrize("players", [4, 5, 6])
def test_a_whole_round_is_scored_correctly(
    real_address: str, clock: FakeClock, created: Created, players: int
) -> None:
    group = start_round_1(real_address, clock, players)
    content = created[0]
    expected = {}
    for number, player in enumerate(group):
        sync = player.connect()["match"]["task"]
        player.open_task(sync)
        perfect = perfect_code(player.task, sync["starter_code"], sync["requirements"])
        right = normal_tests(content, player.task)
        if number == 0:  # Never writes anything
            expected[player.task] = 0
        elif number == 1:  # Only copies the visible answers
            visible = content.task(player.task).visible_tests(1)
            answers = {repr(list(test.inputs)): test.answer for test in visible}
            parameters = perfect.split("(")[1].split(")")[0]
            player.save_code(
                f"def {player.task}({parameters}):\n    return {answers}.get(repr([{parameters}]))"
            )
            hidden = [t for t in content.task(player.task).tests if t not in visible]
            assert len(hidden) == 8
            expected[player.task] = 2
        else:
            player.save_code(perfect)
            expected[player.task] = right
            result = player.run_tests()
            assert [r["passed"] for r in result["results"]] == [True, True]
            assert [r["returned"] for r in result["results"]] == [
                test["answer"] for test in sync["tests"]
            ]

    assert end_round(group, clock) == expected


def test_running_tests_shows_answers_errors_and_prints(real_address: str, clock: FakeClock) -> None:
    player = start_round_1(real_address, clock)[0]
    name = player.task

    player.save_code(f"def {name}(*inputs):\n    print('hi', len(inputs))\n    return 'nope'")
    result = player.run_tests()
    assert result["results"] == [{"passed": False, "returned": "'nope'", "error": None}] * 2
    assert result["printed"].startswith("hi ")

    player.save_code(f"def {name}(*inputs):\n    return 1 / 0")
    clock.advance(3)
    result = player.run_tests()
    assert [(r["passed"], r["returned"]) for r in result["results"]] == [(False, None)] * 2
    assert result["results"][0]["error"] == "Line 2: ZeroDivisionError: division by zero"


def test_endless_loop_still_gets_the_score_it_earned(
    real_address: str, clock: FakeClock, created: Created
) -> None:
    """Loops on the first hidden test, so only the 2 visible ones before it count."""
    group = start_round_1(real_address, clock)
    player = group[0]
    sync = player.connect()["match"]["task"]
    perfect = perfect_code(player.task, sync["starter_code"], sync["requirements"])
    loop = "\ncalls = 0\nreal = " + player.task + f"\ndef {player.task}(*inputs):\n"
    loop += "    global calls\n    calls += 1\n    while calls > 2: pass\n    return real(*inputs)"
    player.save_code(perfect + loop)

    assert end_round(group, clock)[player.task] == 2


# What the sandbox is told


def test_answers_never_reach_the_sandbox(
    address: str, clock: FakeClock, fake: FakeSandbox, created: Created
) -> None:
    group = start_round_1(address, clock)
    group[0].run_tests()
    end_round(group, clock)

    visible_run, *scoring = fake.jobs
    assert len(visible_run["inputs"]) == 2
    assert {job["function"] for job in scoring} == set(created[0].played)
    for job in fake.jobs:
        task = created[0].task(job["function"])
        tests = task.visible_tests(1) if job is visible_run else task.tests
        assert job["inputs"] == [list(test.inputs) for test in tests]
        assert job.keys() == {
            *("code", "function", "inputs", "startup_time", "time"),
            *("memory", "cpus", "processes", "printed_output"),
        }
        assert job["code"] == task.starter_code


# When the sandbox is slow or broken


def test_match_moves_on_when_the_sandbox_never_answers(
    address: str, clock: FakeClock, fake: FakeSandbox
) -> None:
    def hang(_: Job) -> object:
        time.sleep(3)
        return 500

    group = start_round_1(address, clock)
    fake.answer = hang
    clock.advance(240)
    time.sleep(0.5)
    match = group[1].connect()["match"]
    assert (match["phase"], match["task"]["editable"]) == ("round_1", False)

    clock.advance(30)
    for player in (group[0], group[1]):
        scores = player.wait_for("standup_data", patience=2)["standup"]["scores"]
        assert [score["passed"] for score in scores] == [0] * 4


def test_match_moves_on_when_some_runs_fail(
    address: str, clock: FakeClock, fake: FakeSandbox, created: Created
) -> None:
    group = start_round_1(address, clock)
    broken, ok = group[0].task, group[1].task

    def answer(job: Job) -> object:
        tests = created[0].task(job["function"]).tests
        right = [{"value": test.answer, "error": None} for test in tests]
        answers = {broken: 503, ok: {"results": right, "printed": ""}}
        return answers.get(job["function"], all_zero(job))

    fake.answer = answer
    scores = end_round(group, clock)
    assert (scores[broken], scores[ok]) == (0, 10)


# Keeping code


def test_refreshing_keeps_edits_sent_just_before(address: str, clock: FakeClock) -> None:
    player = start_round_1(address, clock)[0]
    for n in range(20):
        for part in range(5):  # All still on their way when the page closes
            player.send_edit(player.type_code(f"# page {n}, part {part}"))
        assert player.socket
        player.socket.close()

        player = ScriptedPlayer(address, token=player.token)
        player.open_task(player.connect()["match"]["task"])
        assert player.code == f"# page {n}, part 4"


def test_edits_arriving_after_the_new_page_connected_are_kept(
    address: str, clock: FakeClock
) -> None:
    """A slow network can deliver the old page's last edits after the new page has loaded."""
    old = start_round_1(address, clock)[0]
    new = ScriptedPlayer(address, token=old.token)
    new.task = old.task
    sync = new.connect()
    for part in range(5):
        old.send_edit(old.type_code(f"# part {part}"))

    wait_for_code(new, sync, "# part 4")
    new.save_code("# typed in the new page")
    assert old.wait_for_close() == 4001


def wait_for_code(player: ScriptedPlayer, sync: Message, code: str) -> None:
    """The last edits may arrive in a second state_sync."""
    player.open_task(sync["match"]["task"])
    while player.code != code:
        player.open_task(player.wait_for("state_sync")["match"]["task"])


def test_edits_after_the_round_are_refused(address: str, clock: FakeClock) -> None:
    group = start_round_1(address, clock)
    player = group[0]
    player.save_code("# in time")

    clock.advance(240)  # Straight away, before the server has looked at its timers
    player.send_edit(player.type_code("# too late"))
    assert player.wait_for("error")["error"] == "NOT_NOW"
    for other in group:
        other.wait_for("standup_data", patience=30)
    player.send_edit(player.type_code("# even later"))
    assert player.wait_for("error")["error"] == "NOT_NOW"
    player.send(type="run_tests", task=player.task)
    assert player.wait_for("error")["error"] == "NOT_NOW"

    again = ScriptedPlayer(address, token=player.token)
    match = again.connect()["match"]
    again.open_task(match["task"])
    assert again.code == "# in time"
    assert not match["task"]["editable"]
    assert len(match["standup"]["scores"]) == 4


def test_missing_edit_shows_up_in_the_reply(address: str, clock: FakeClock) -> None:
    player = start_round_1(address, clock)[0]
    start = player.code
    player.type_code("# lost on the way")
    player.send_edit(player.type_code("# arrives"))

    state = base64.b64decode(player.wait_for("code_saved")["state"])
    assert state != player.doc.get_state()
    player.send_edit(player.doc.get_update(state))  # Everything the server is missing
    assert base64.b64decode(player.wait_for("code_saved")["state"]) == player.doc.get_state()

    again = ScriptedPlayer(address, token=player.token)
    again.open_task(again.connect()["match"]["task"])
    assert again.code == "# arrives" != start


def test_code_over_10_kb_is_refused_until_it_is_shorter(address: str, clock: FakeClock) -> None:
    player = start_round_1(address, clock)[0]
    player.save_code("é" * 5 * 1024)
    saved = player.doc.get_state()

    player.send_edit(player.type_code("é" * 5 * 1024 + "x"))
    assert player.wait_for("error")["error"] == "CODE_TOO_LONG"
    player.type_code("# short again")
    player.send_edit(player.doc.get_update(saved))
    player.wait_for("code_saved")

    again = ScriptedPlayer(address, token=player.token)
    again.open_task(again.connect()["match"]["task"])
    assert again.code == "# short again"


def other_root() -> bytes:
    doc: Doc[Text] = Doc()
    doc["hidden"] = Text("x")
    return doc.get_update()


def wrong_type() -> bytes:
    doc: Doc[Array[Any]] = Doc()
    doc["code"] = Array([{"a": 1}])
    return doc.get_update()


def test_broken_edits_change_nothing(address: str, clock: FakeClock) -> None:
    player = start_round_1(address, clock)[0]
    player.save_code("# safe")

    for update in (b"", b"\x00", b"\xff" * 30, b"garbage", other_root()):
        player.send_edit(update)
        assert player.wait_for("error")["error"] == "BAD_INPUT"
    player.send(type="task_edit", task=player.task, update="not base64!")
    assert player.wait_for("error")["error"] == "BAD_INPUT"
    player.send_edit(wrong_type())  # Whatever happens, the match has to survive

    again = ScriptedPlayer(address, token=player.token)
    again.open_task(again.connect()["match"]["task"])
    assert again.code == "# safe"


def test_endless_editing_is_refused(clock: FakeClock, fake: FakeSandbox) -> None:
    config = Config()
    small = replace(config, web=replace(config.web, code_history=2000))
    with connected(fake) as sandbox, running_server(small, clock, sandbox) as address:
        player = start_round_1(address, clock)[0]
        for n in range(1000):  # Each edit from a different browser, so Yjs can't tidy them up
            whole = player.doc.get_update()
            player.doc = Doc()
            player.doc.apply_update(whole)
            player.send_edit(player.type_code(str(n)))
            reply = player.next_message()
            if reply["type"] == "error":
                break
        assert reply["error"] == "CODE_TOO_LONG"


# Limits


def test_tests_run_every_3_seconds_and_one_at_a_time(
    address: str, clock: FakeClock, fake: FakeSandbox
) -> None:
    player = start_round_1(address, clock)[0]
    slow: Future[None] = Future()
    fake.answer = lambda job: slow.result() or all_zero(job)
    run = {"type": "run_tests", "task": player.task}

    player.send(**run)
    wait_until(lambda: len(fake.jobs) == 1)
    clock.advance(3)
    player.send(**run)
    assert player.wait_for("error")["error"] == "TOO_FAST"  # The first hasn't finished
    slow.set_result(None)
    player.wait_for("test_result")
    player.send(**run)
    player.wait_for("test_result")
    clock.advance(2.9)
    player.send(**run)
    assert player.wait_for("error")["error"] == "TOO_FAST"
    clock.advance(0.1)
    player.run_tests()


def test_nothing_can_be_done_before_round_1(address: str) -> None:
    group = fill_room(address, 4)
    for _ in ("lobby", "briefing"):
        group[0].send(type="run_tests", task="order_cost")
        assert group[0].wait_for("error")["error"] == "NOT_NOW"
        group[0].post("/start")


# Secrets


def test_players_never_receive_what_they_shouldnt(
    address: str, clock: FakeClock, created: Created
) -> None:
    group = start_round_1(address, clock, players=6)
    for player in group:
        player.save_code(f"# private code of {player.nickname}")
        player.run_tests()
    for player, other in zip(group, [*group[1:], group[0]], strict=True):
        player.send(type="run_tests", task=other.task)
        assert player.wait_for("error")["message"] == "That isn't your task."
        player.send(type="run_tests", task="made_up")
        assert player.wait_for("error")["message"] == "That isn't your task."
        player.send(type="task_edit", task=other.task, update="AAA=")
        assert player.wait_for("error")["error"] == "NOT_NOW"
        assert player.socket
        player.socket.close()
        player.connect()
    end_round(group, clock)
    for player in group:
        player.connect()

    content = created[0]
    roles: list[str] = []
    for player in group:
        everything = "".join(player.heard)
        told = {role for role in ("civilian", "imposter") if f'"role":"{role}"' in everything}
        assert len(told) == 1
        roles += told
        for other in group:
            if other is player:
                continue
            assert other.token and other.token not in everything
            mine = "private code of " + other.nickname
            assert mine not in everything
            assert mine not in "".join(documents(player))
            rules = content.task(other.task).requirements(1)
            rule = json.dumps(rules[0])
            assert rule in everything  # From the standup, but not before it
            assert all(rule not in text for text in before_standup(player))
        for task in content.tasks:
            for rule in task.requirements(3)[1:]:
                assert json.dumps(rule) not in everything
            visible = task.visible_tests(1) if task.name == player.task else []
            calls = {f"{task.name}({', '.join(map(repr, t.inputs))})": t for t in task.tests}
            for call, test in calls.items():
                assert (json.dumps(call) in everything) == (test in visible)
        assert '"twist' not in everything
        assert "orders" not in everything
    assert sorted(roles) == ["civilian"] * 5 + ["imposter"]


def before_standup(player: ScriptedPlayer) -> list[str]:
    first = next(n for n, text in enumerate(player.heard) if '"standup_data"' in text)
    return player.heard[:first]


def documents(player: ScriptedPlayer) -> list[str]:
    """Every Yjs document they were sent, as readable text."""
    found: list[str] = []
    for text in player.heard:
        message = json.loads(text)
        task = (message.get("match") or message).get("task")
        if isinstance(task, dict):
            found.append(base64.b64decode(task["code"]).decode("utf-8", "ignore"))
    assert found
    return found
