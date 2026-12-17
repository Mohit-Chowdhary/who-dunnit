"""Every rule about phases, votes, leaving and winning, on one match without a server."""

import random
import time
from collections.abc import Sequence
from concurrent.futures import Future
from functools import cache
from typing import Any, cast

import pytest
from app.config import Config, MatchRules
from app.errors import ErrorCode, GameError
from app.match import Match, RunTests, Settings, Vote
from app.packs import CompanyName, MatchContent, create_match
from app.sandbox import Result, Run, Sandbox
from tests.fake_sandbox import solve
from tests.scripted_players import FakeClock

Sent = dict[str, Any]
SETTINGS = Settings(200, 60, 210, 70, 220, 80, 90, "geronimos")
LENGTHS = {
    **{"briefing": 20, "round_1": 200, "standup_1": 60, "round_2": 210, "standup_2": 70},
    **{"round_3": 220, "final_standup": 80, "early_final_vote": 80, "repair": 90},
}


@cache
def content_for(players: int) -> MatchContent:
    return create_match("geronimos", players, seed=players, rules=MatchRules())


@pytest.fixture(autouse=True)
def quick_creation(monkeypatch: pytest.MonkeyPatch) -> None:
    def ready(company: CompanyName, players: int, seed: int, rules: MatchRules) -> MatchContent:
        return content_for(players)

    monkeypatch.setattr("app.match._match.create_match", ready)


class Table:
    """A match, its clock, and everything each player has been sent."""

    def __init__(self, players: int = 6) -> None:
        self.content = content_for(players)
        self.clock = FakeClock()
        self.players = [f"p{n}" for n in range(1, players + 1)]
        self.sent: dict[str, list[Sent]] = {player: [] for player in self.players}
        self.knows = 3  # How good everyone's code is. 0 crashes
        self.wrong_orders = 0  # How many system tests the last task gets wrong
        self.stuck = False  # The sandbox never answers
        self.match = Match(
            Config(),
            self.clock,
            cast(Sandbox, self),
            SETTINGS,
            self.players,
            random.Random(7).getrandbits(64),
            lambda player, message: self.sent[player].append(message.model_dump()),
        )
        roles = {p: self.match.view(p).role for p in self.players}
        self.imposter = next(p for p in self.players if roles[p] == "imposter")
        self.civilians = [p for p in self.players if p != self.imposter]

    def run(self, code: str, function: str, inputs: Sequence[Sequence[Any]]) -> Future[Run]:
        """Stands in for the sandbox."""
        future: Future[Run] = Future()
        if self.stuck:
            return future
        job = {"code": f"# knows {self.knows}" if self.knows else "", "function": function}
        answers = solve(job | {"inputs": inputs}, self.content)["results"]
        results = [Result(**answer) for answer in answers]
        if len(inputs) == 20 and function == self.content.tasks[-1].name:
            results[: self.wrong_orders] = [Result(value=-1)] * self.wrong_orders
        future.set_result(Run(results, "printed"))
        return future

    def wait(self, seconds: float) -> None:
        self.clock.advance(seconds)
        self.match.move_time_forward()

    def go_to(self, phase: str) -> None:
        """Let each phase run out until this one starts."""
        for _ in range(500):
            view = self.match.view(self.players[0])
            if view.phase == phase:
                return
            if view.ends_at and view.ends_at > self.clock.now:
                self.wait(view.ends_at - self.clock.now)
            else:
                time.sleep(0.01)  # The match is created in another thread
        raise AssertionError(f"It never reached {phase}")

    def vote(self, **votes: str | None) -> None:
        for voter, target in votes.items():
            self.match.handle(voter, Vote(type="vote", target=target))

    def vote_out(self, target: str) -> None:
        """Everyone who can votes for them, and the standup ends."""
        for voter in self.players:
            if self.match.status(voter) == "connected" and voter != target:
                self.vote(**{voter: target})
        self.wait(80)
        assert self.match.status(target) == "voted_out"

    def remove(self, *players: str) -> None:
        """They close their tab and never come back. Nobody's timer runs out meanwhile."""
        for player in players:
            self.match.set_connected(player, False)
            self.clock.advance(1)
        self.wait(120)

    def last(self, player: str, kind: str) -> Sent:
        return next(m for m in reversed(self.sent[player]) if m["type"] == kind)

    def outcome(self) -> tuple[str, str]:
        told = [p for p in self.players if self.match.status(p) != "removed"]
        results = [self.last(player, "game_over")["result"] for player in told]
        result = results[0]
        assert all(r == result for r in results)
        assert result["imposter"] == self.imposter
        return result["winner"], result["reason"]

    def task_of(self, player: str) -> str:
        return self.content.played[self.players.index(player)]


# Phases


def test_every_phase_happens_in_order_with_its_own_length() -> None:
    table = Table()
    started = table.clock.now
    table.go_to("final_standup")
    table.vote_out(table.civilians[0])
    table.go_to("results")

    phases = [m for m in table.sent["p1"] if m["type"] == "phase_changed"]
    assert [m["phase"] for m in phases] == [
        *("briefing", "round_1", "standup_1", "round_2", "standup_2", "round_3"),
        *("final_standup", "repair", "system_tests", "results"),
    ]
    expected = started
    for message in phases[:-2]:
        expected += LENGTHS[message["phase"]]
        assert message["ends_at"] == expected
    assert [m["ends_at"] for m in phases[-2:]] == [None, None]


@pytest.mark.parametrize("phase", ["round_1", "round_2", "round_3", "repair"])
def test_each_round_shows_its_own_2_tests_and_every_rule_so_far(phase: str) -> None:
    table = Table()
    number = {"round_1": 1, "round_2": 2, "round_3": 3, "repair": 3}[phase]
    if phase == "repair":
        table.go_to("final_standup")
        table.vote_out(table.civilians[0])
    table.go_to(phase)
    for player in table.players:
        content = table.content.task(table.task_of(player))
        opened = table.match.status(player) == "voted_out"
        kind = "task_opened" if opened else "your_task"
        tests = content.visible_tests(number)
        assert len(tests) == 2
        for task in (self_view(table, player, opened), table.last(player, kind)["task"]):
            assert task["requirements"] == content.requirements(number)
            assert [test["answer"] for test in task["tests"]] == [repr(t.answer) for t in tests]
            assert [test["call"] for test in task["tests"]] == [
                f"{content.name}({', '.join(map(repr, t.inputs))})" for t in tests
            ]


def self_view(table: Table, player: str, opened: bool) -> Sent:
    view = table.match.view(player).model_dump()
    task: Sent = view["opened_tasks"][0] if opened else view["task"]
    return task


@pytest.mark.parametrize(("knows", "kinds"), [(1, 1), (2, 2), (3, 3)])
def test_standups_show_the_score_of_the_latest_code(knows: int, kinds: int) -> None:
    table = Table()
    table.knows = knows
    table.go_to("final_standup")
    order = ["normal", "twist_1", "twist_2"][:kinds]
    for score in table.last("p1", "standup_data")["standup"]["scores"]:
        tests = table.content.task(score["task"]).tests
        assert score["passed"] == sum(test.kind in order for test in tests)
        assert score["requirements"] == table.content.task(score["task"]).requirements(3)


def test_code_is_shown_from_standup_2() -> None:
    table = Table()
    for phase, shown in [("standup_1", False), ("standup_2", True), ("final_standup", True)]:
        table.go_to(phase)
        scores = table.last("p1", "standup_data")["standup"]["scores"]
        assert all((score["code"] is not None) == shown for score in scores)
        assert table.match.view("p1").model_dump()["standup"]["scores"] == scores


# Voting


@pytest.mark.parametrize("phase", ["standup_2", "final_standup"])
@pytest.mark.parametrize(
    ("votes", "out"),
    [
        ({"p1": "p2", "p3": "p2", "p4": "p5"}, "p2"),
        ({"p1": "p2"}, "p2"),  # Saying nothing isn't a skip
        ({"p2": "p1", "p3": "p1", "p4": "p2"}, "p1"),
        ({"p1": "p2", "p2": "p1"}, None),
        ({"p1": "p2", "p2": "p1", "p3": "p4", "p4": "p3", "p5": None}, None),
        ({"p1": "p2", "p2": "p1", "p3": "p2", "p4": "p1", "p5": "p3"}, None),
        ({"p1": None, "p2": None, "p3": "p4"}, None),
        ({"p1": None, "p2": "p4"}, None),  # A tie between skipping and someone
        ({"p1": None, "p2": "p4", "p3": "p4"}, "p4"),
        ({p: None for p in ("p1", "p2", "p3", "p4", "p5", "p6")}, None),
        ({"p1": "p6"}, "p6"),
        ({}, None),
    ],
)
def test_who_is_voted_out(phase: str, votes: dict[str, str | None], out: str | None) -> None:
    table = Table()
    table.go_to(phase)
    table.vote(**votes)
    for player in table.players:
        expected = {"target": votes[player]} if player in votes else None
        assert table.match.view(player).model_dump()["my_vote"] == expected
    table.wait(80)
    for player in table.players:
        assert table.last(player, "vote_result") == {"type": "vote_result", "out": out}
    statuses = {p: table.match.status(p) for p in table.players}
    assert statuses == {p: "voted_out" if p == out else "connected" for p in table.players}


def test_changed_votes_count_once() -> None:
    table = Table()
    table.go_to("standup_2")
    table.vote(p1="p2", p3="p2", p4="p5")
    table.vote(p1="p5", p3=None)
    table.vote(p3="p5")
    table.wait(80)
    assert table.last("p1", "vote_result")["out"] == "p5"


def test_votes_dont_carry_over_to_the_next_standup() -> None:
    table = Table()
    table.go_to("standup_2")
    table.vote(p1="p2", p2="p1")
    table.go_to("final_standup")
    assert table.match.view("p1").my_vote is None
    table.wait(80)
    assert table.last("p1", "vote_result")["out"] is None


@pytest.mark.parametrize("phase", ["briefing", "round_1", "standup_1", "round_2", "round_3"])
def test_no_voting_outside_the_later_standups(phase: str) -> None:
    table = Table()
    table.go_to(phase)
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        table.vote(p1="p2")


def test_players_who_are_out_cant_vote_or_be_voted_for() -> None:
    table = Table()
    out, removed, voter = table.civilians[:3]
    table.go_to("standup_2")
    table.vote_out(out)
    table.remove(removed)
    table.go_to("final_standup")
    with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
        table.vote(**{out: voter})
    for target in (out, removed, voter, "p99", ""):
        with pytest.raises(GameError, match=ErrorCode.BAD_INPUT):
            table.vote(**{voter: target})


def test_votes_by_and_for_a_removed_player_are_dropped() -> None:
    table = Table()
    table.go_to("standup_2")
    gone, a, b, c = table.civilians[:4]
    table.match.set_connected(gone, False)
    table.clock.advance(60)
    table.match.set_connected(gone, True)
    table.vote(**{gone: a, b: gone, c: gone, a: b})
    table.match.set_connected(gone, False)
    table.match._ends_at = table.clock.now + 130  # A longer standup
    table.wait(120)
    assert table.match.status(gone) == "removed"
    assert table.match.view(b).my_vote is None
    table.wait(10)
    assert table.last(a, "vote_result")["out"] == b


def test_voting_out_the_imposter_changes_nothing_anyone_can_see() -> None:
    """The messages are the same as for a civilian, apart from the ID and the task."""
    seen = []
    for who in ("imposter", "civilian"):
        table = Table()
        table.go_to("standup_2")
        out = table.imposter if who == "imposter" else table.civilians[0]
        watcher = table.civilians[1]
        before = len(table.sent[watcher])
        table.vote_out(out)
        assert table.match.phase == "round_3"
        messages = table.sent[watcher][before:]
        seen.append([(m["type"], sorted(m)) for m in messages])
        assert "imposter" not in str(messages)
        assert "civilian" not in str(messages)
    assert seen[0] == seen[1]


# Winning


@pytest.mark.parametrize(
    ("wrong", "winner"), [(0, "civilians"), (4, "civilians"), (5, "imposter"), (20, "imposter")]
)
def test_16_of_20_orders_wins_and_15_loses(wrong: int, winner: str) -> None:
    table = Table(6)
    table.wrong_orders = wrong
    table.go_to("results")
    assert table.outcome() == (winner, "system_tests")
    result = table.last("p1", "game_over")["result"]
    assert result["orders"] == [False] * wrong + [True] * (20 - wrong)
    assert result["orders_to_win"] == 16


def test_imposter_can_win_after_being_voted_out() -> None:
    table = Table()
    table.go_to("standup_2")
    table.vote_out(table.imposter)
    table.knows = 0
    table.go_to("results")
    assert table.outcome() == ("imposter", "system_tests")


@pytest.mark.parametrize("players", [4, 5, 6])
@pytest.mark.parametrize("value", ["text", [], -5, 1.5, True, [["x"]], 10**4000])
def test_strange_answers_fail_orders_without_breaking_the_match(players: int, value: Any) -> None:
    """The server's own versions of dropped tasks are given whatever players return."""
    table = Table(players)
    table.go_to("final_standup")
    real = table.run

    def strange(code: str, function: str, inputs: Sequence[Sequence[Any]]) -> Future[Run]:
        first = function == table.content.played[0]
        try:
            run = real(code, function, inputs)
        except Exception:  # These tests' solutions don't have to cope with strange inputs
            run = Future()
            run.set_result(Run([Result(error="crashed") for _ in inputs], ""))
        if first:
            run = Future()
            run.set_result(Run([Result(value=value) for _ in inputs], ""))
        return run

    table.run = strange  # type: ignore[method-assign]
    table.go_to("results")
    assert table.outcome()[1] == "system_tests"


def test_a_crash_fails_only_its_own_orders() -> None:
    table = Table(6)
    table.go_to("final_standup")
    real, given = table.run, {}

    def crashing(code: str, function: str, inputs: Sequence[Sequence[Any]]) -> Future[Run]:
        given[function] = len(inputs)
        future = real(code, function, inputs)
        if function == "check_toppings":
            future.result().results[:3] = [Result(error="crashed")] * 3
        return future

    table.run = crashing  # type: ignore[method-assign]
    table.go_to("results")
    assert table.last("p1", "game_over")["result"]["orders"] == [False] * 3 + [True] * 17
    assert given["check_toppings"] == 20
    assert given["bake_time"] == 17  # Nothing is made up for the crashed ones


def test_match_ends_even_if_the_system_tests_never_finish() -> None:
    table = Table()
    table.go_to("final_standup")
    table.stuck = True
    table.go_to("system_tests")
    table.wait(59)
    assert table.match.phase == "system_tests"
    table.wait(1)
    assert table.outcome() == ("imposter", "system_tests")


# Opened tasks and repair


def test_repair_is_skipped_when_nothing_is_open() -> None:
    table = Table()
    table.go_to("results")
    assert "repair" not in [m.get("phase") for m in table.sent["p1"]]


def test_in_repair_only_opened_tasks_can_be_used() -> None:
    table = Table()
    out, other = table.civilians[:2]
    table.go_to("final_standup")
    table.vote_out(out)
    assert table.match.phase == "repair"
    for player in table.players:
        view = table.match.view(player)
        assert [task.name for task in view.opened_tasks] == [table.task_of(out)]
        assert view.opened_tasks[0].editable == (player != out)
        assert view.task is None if player == out else not view.task.editable  # type: ignore[union-attr]
    run(table, other, out)
    for player, task in [(other, other), (out, out)]:
        with pytest.raises(GameError, match=ErrorCode.NOT_NOW):
            run(table, player, task)


def test_nobody_is_removed_in_repair() -> None:
    table = Table(4)
    gone = table.imposter
    table.go_to("final_standup")
    table.match.set_connected(gone, False)
    table.vote(**{table.civilians[0]: table.civilians[1]})
    table.wait(80)
    table.match._ends_at = table.clock.now + 1000  # A repair that outlasts their absence
    table.wait(130)
    assert (table.match.phase, table.match.status(gone)) == ("repair", "reconnecting")
    assert len(table.match.view(table.civilians[0]).opened_tasks) == 1
    table.match.set_connected(gone, True)
    assert table.match.status(gone) == "connected"
    table.go_to("results")
    assert table.outcome() == ("civilians", "system_tests")


def run(table: Table, player: str, owner: str) -> None:
    table.match.handle(player, RunTests(type="run_tests", task=table.task_of(owner)))


def test_one_test_run_at_a_time_across_every_task() -> None:
    table = Table()
    out, player, other = table.civilians[:3]
    table.go_to("standup_2")
    table.vote_out(out)
    run(table, player, player)
    with pytest.raises(GameError, match=ErrorCode.TOO_FAST):
        run(table, player, out)
    run(table, other, out)  # Someone else can
    table.wait(3)
    run(table, player, out)
    table.wait(0)
    assert table.last(player, "test_result")["task"] == table.task_of(out)


# Leaving

EARLY = ("briefing", "round_1", "standup_1")
LATER = ("round_2", "standup_2", "round_3", "final_standup")


@pytest.mark.parametrize("phase", [*EARLY, *LATER])
@pytest.mark.parametrize("left", range(5))
def test_the_disconnect_table(phase: str, left: int) -> None:
    """6 players, where `left` civilians are removed. The match is over once 4 are."""
    table = long_table(phase)
    table.remove(*table.civilians[:left])
    here = table.match.phase
    assert [p for p in table.players if table.match.status(p) == "removed"] == sorted(
        table.civilians[:left]
    )
    if left == 4:
        assert here == "results"
        assert table.outcome() == ("imposter", "too_few_players")
    elif left == 3 and phase in EARLY:
        assert here == "early_final_vote"
    else:
        assert here == phase


@pytest.mark.parametrize("phase", [*EARLY, *LATER])
@pytest.mark.parametrize("first", [0, 3])
def test_removing_the_imposter_wins_at_once(phase: str, first: int) -> None:
    """Even if it would also leave too few players for anything else."""
    table = long_table(phase)
    table.remove(*table.civilians[:first], table.imposter)
    assert table.match.phase == "results"
    assert table.outcome() == ("civilians", "imposter_left")
    assert table.last(table.civilians[-1], "game_over")["result"]["orders"] is None


def long_table(phase: str) -> Table:
    """At the start of a phase that outlasts anyone's absence."""
    table = Table()
    table.go_to(phase)
    table.match._ends_at = table.clock.now + 1000
    return table


@pytest.mark.parametrize("first_vote", ["imposter", "civilian"])
def test_a_voted_out_player_leaving_changes_nothing(first_vote: str) -> None:
    table = Table(4)
    table.go_to("standup_2")
    out = table.imposter if first_vote == "imposter" else table.civilians[0]
    table.vote_out(out)
    before = len(table.sent[table.civilians[1]])
    table.remove(out)
    assert (table.match.phase, table.match.status(out)) == ("round_3", "voted_out")
    assert len(table.sent[table.civilians[1]]) == before
    table.match.set_connected(out, True)
    assert table.match.view(out).phase == "round_3"


def test_voted_out_players_dont_count_as_active() -> None:
    table = Table(4)
    table.go_to("standup_2")
    table.vote_out(table.imposter)
    table.remove(table.civilians[0])
    assert table.outcome() == ("imposter", "too_few_players")


@pytest.mark.parametrize("phase", EARLY)
@pytest.mark.parametrize("caught", [True, False])
def test_early_final_vote_decides_the_winner(phase: str, caught: bool) -> None:
    table = Table(4)
    table.go_to(phase)
    table.match._ends_at = table.clock.now + 1000
    table.remove(table.civilians[0])
    table.go_to("early_final_vote")
    ends_at = table.last(table.imposter, "phase_changed")["ends_at"]
    assert ends_at == table.clock.now + 80
    scores = table.last(table.imposter, "standup_data")["standup"]["scores"]
    assert len(scores) == (0 if phase == "briefing" else 4)
    for score in scores:
        tests = table.content.task(score["task"]).tests
        assert (score["passed"], score["code"]) == (len(tests), None)
        assert len(score["requirements"]) == 1
    if caught:
        table.vote(**{table.civilians[1]: table.imposter})
    table.wait(80)
    assert table.outcome() == ("civilians" if caught else "imposter", "early_vote")


def test_leaving_during_an_early_final_vote() -> None:
    table = Table(4)
    table.go_to("standup_1")
    table.match._ends_at = table.clock.now + 1000
    table.remove(table.civilians[0])
    table.match._ends_at = table.clock.now + 1000
    table.remove(table.civilians[1])
    assert table.outcome() == ("imposter", "too_few_players")


def test_leaving_while_a_round_is_being_scored() -> None:
    table = Table(4)
    table.go_to("round_1")
    table.wait(100)
    for player in table.civilians[:2]:
        table.match.set_connected(player, False)
        table.clock.advance(10)
    table.stuck = True
    table.wait(80)
    table.wait(20)  # The first is removed, while the scores aren't in yet
    assert table.match.view(table.imposter).phase == "round_1"
    table.wait(9.9)
    assert table.match.view(table.imposter).phase == "round_1"
    table.wait(0.1)
    assert table.outcome() == ("imposter", "too_few_players")


def test_nobody_is_removed_after_the_final_vote() -> None:
    table = Table()
    table.go_to("final_standup")
    table.vote_out(table.civilians[0])
    table.match._ends_at = table.clock.now + 1000
    table.remove(*table.players)
    assert table.match.phase == "repair"
    table.match._ends_at = table.clock.now
    table.go_to("results")
    table.remove(*table.players)
    assert "removed" not in [table.match.status(p) for p in table.players]


def test_coming_back_restarts_the_2_minutes() -> None:
    table = long_table("round_2")
    player = table.civilians[0]
    for _ in range(3):
        table.match.set_connected(player, False)
        table.wait(119)
        assert table.match.status(player) == "reconnecting"
        table.match.set_connected(player, True)
        assert table.match.status(player) == "connected"
    table.match.set_connected(player, False)
    table.wait(120)
    assert table.match.status(player) == "removed"


def test_removed_players_are_told_nothing_more() -> None:
    table = long_table("round_2")
    player = table.civilians[0]
    table.match.set_connected(player, False)
    before = len(table.sent[player])
    table.wait(120)
    table.match._ends_at = table.clock.now
    table.go_to("results")
    assert len(table.sent[player]) == before
