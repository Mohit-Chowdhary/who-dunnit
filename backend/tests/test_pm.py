"""Checks what the PM says and how often, against docs/09-pm-messages.md."""

import random
import re
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import get_args

import pytest
from app.config import PmChances
from app.packs import CompanyName
from app.pm import Moment, Pm
from tests.match_table import QUIET, Sent, Table

pytestmark = pytest.mark.usefixtures("quick_creation")

DOC = (Path(__file__).parents[2] / "docs" / "09-pm-messages.md").read_text(encoding="utf-8")
COMPANIES: tuple[CompanyName, ...] = ("geronimos", "mvideo", "blaute")
DEADLINE = "This is going so well that I've moved the deadline closer."
COMMENTS = replace(QUIET, results_comment=1)  # After every round, and nothing else optional


def everything_said(company: CompanyName) -> dict[Moment, list[str]]:
    """Ask for every moment until the PM has nothing left."""
    pm = Pm(company, random.Random(1), PmChances(1, 1, 1, 1))
    said: dict[Moment, list[str]] = {}
    for moment in get_args(Moment):
        said[moment] = []
        while line := pm.say(moment):
            assert line.moves_deadline == (line.text == DEADLINE)
            said[moment].append(line.text)
            assert len(said[moment]) < 100, "The PM never runs out"
    return said


def said_to(table: Table, player: str) -> list[tuple[str, Sent]]:
    """What the PM told them, with the phase it came in."""
    phase, found = "", []
    for message in table.sent[player]:
        if message["type"] == "phase_changed":
            phase = message["phase"]
        elif message["type"] == "pm_message":
            found.append((phase, message))
    return found


# Lines


def test_the_pm_says_exactly_what_is_in_the_doc() -> None:
    written = set()
    for section in DOC.split("\n## "):
        if section.startswith("imwong's answers"):
            continue
        for line in section.splitlines():
            if line.startswith("> "):
                written.add(line[2:])
            elif line.startswith('- "'):  # Sometimes with a follow-up in quotes, or a note in bold
                parts = re.findall(r'(?:^- |Followed by: )"(.*?)"(?= Followed| \*\*|$)', line)
                written.add("\n".join(parts).replace("_", ""))
    said = {text for c in COMPANIES for texts in everything_said(c).values() for text in texts}

    assert len(said) > 100
    assert said == written


def test_nothing_is_repeated_and_companies_keep_their_own_lines() -> None:
    by_company = {company: everything_said(company) for company in COMPANIES}
    for said in by_company.values():
        lines = [text for texts in said.values() for text in texts]
        assert len(lines) == len(set(lines))
    for moment in ("briefing", "win", "loss"):
        lines = [text for said in by_company.values() for text in said[moment]]
        assert len(lines) == len(set(lines))
    assert [bool(by_company[c]["coding_callout"]) for c in COMPANIES] == [False, False, True]


@pytest.mark.parametrize(
    ("moment", "share"),
    [
        *[(moment, 1) for moment in ("briefing", "twist", "imwong", "win", "loss", "early_vote")],
        *[("bad_results", 1 / 2), ("good_results", 1 / 2), ("repair", 1 / 3)],
        *[("coding_callout", 1 / 3), ("missing_interns", 1 / 10)],
    ],
)
def test_how_often_the_pm_speaks(moment: Moment, share: float) -> None:
    tries = 3000
    said = sum(
        Pm("blaute", random.Random(seed), PmChances()).say(moment) is not None
        for seed in range(tries)
    )
    assert said / tries == pytest.approx(share, abs=0.03)


# In a match


@pytest.mark.parametrize("company", COMPANIES)
def test_when_the_pm_speaks_in_whole_matches(company: CompanyName) -> None:
    phases: Counter[str] = Counter()
    matches = 60
    for seed in range(matches):
        table = Table(6, PmChances(), company, seed)
        table.knows = seed % 4
        table.go_to("final_standup")
        table.vote_out(table.civilians[0])
        table.go_to("results")
        heard = said_to(table, "p1")
        texts = [message["said"]["text"] for _, message in heard]
        for player in table.players:
            assert [m["said"]["text"] for _, m in said_to(table, player)] == texts
            assert table.match.view(player).pm is None  # The ending takes its place
        ending = table.last("p1", "game_over")["result"]["ending"]
        assert len({*texts, ending}) == len(texts) + 1
        phases.update(phase for phase, _ in heard)
    assert phases["briefing"] == phases["round_3"] == matches
    assert phases["round_2"] == 2 * matches  # A twist, then imwong
    for standup in ("standup_1", "standup_2", "final_standup"):
        assert 0.25 < phases[standup] / matches < 0.75
    assert 0.1 < phases["repair"] / matches < 0.6
    assert phases["round_1"] == 0


@pytest.mark.parametrize("company", COMPANIES)
def test_callouts_only_come_in_blaute_rounds_1_and_3(company: CompanyName) -> None:
    rounds: Counter[str] = Counter()
    moments = set()
    matches = 40
    for seed in range(matches):
        table = Table(4, replace(QUIET, coding_callout=1 / 3), company, seed)
        table.go_to("round_1")
        while table.match.phase != "results":
            before = len(table.sent["p1"])
            table.wait(5)
            for message in table.sent["p1"][before:]:
                if message["type"] == "pm_message" and message["callout"]:
                    view = table.match.view("p1")
                    rounds[view.phase] += 1
                    moments.add((view.ends_at or 0) - table.clock.now)
                    # It's a passing joke, so the PM's box keeps what it had
                    assert view.pm and view.pm.text != message["said"]["text"]
        for phase, count in Counter(p for p, m in said_to(table, "p1") if m["callout"]).items():
            assert (phase in ("round_1", "round_3"), count) == (True, 1)
    if company == "blaute":
        assert rounds.keys() == {"round_1", "round_3"}
        assert all(0.1 < count / matches < 0.6 for count in rounds.values())
        assert len(moments) > 8
    else:
        assert not rounds


def test_twists_come_with_your_own_rule_in_plain_words() -> None:
    table = Table()
    for number, phase in [(2, "round_2"), (3, "round_3")]:
        table.go_to(phase)
        jokes = set()
        for player in table.players:
            content = table.content.task(table.task_of(player))
            said = table.last(player, "pm_message")["said"]
            assert said["rule"] == content.requirements(number)[number - 1]
            assert table.match.view(player).model_dump()["pm"] == said
            jokes.add(said["text"])
        assert len(jokes) == 1


@pytest.mark.parametrize("knows", [0, 1, 2, 3])
def test_results_comments_fit_the_results(knows: int) -> None:
    lines = everything_said("geronimos")
    table = Table(chances=COMMENTS)
    table.knows = knows
    for number, phase in enumerate(("standup_1", "standup_2", "final_standup"), 1):
        table.go_to(phase)
        possible = passed = 0
        for task in table.content.tasks:
            kinds = ["normal", "twist_1", "twist_2"][:number]
            possible += sum(test.kind in kinds for test in task.tests)
            passed += sum(test.kind in kinds[:knows] for test in task.tests)
        kind: Moment = "bad_results" if passed < possible / 2 else "good_results"
        assert table.last("p1", "pm_message")["said"]["text"] in lines[kind]


def test_what_the_pm_says_doesnt_depend_on_who_was_voted_out() -> None:
    for seed in range(15):
        heard = []
        for who in ("imposter", "civilian"):
            table = Table(chances=PmChances(), seed=seed)
            table.go_to("standup_2")
            table.vote_out(table.imposter if who == "imposter" else table.civilians[0])
            table.go_to("results")
            heard.append(said_to(table, table.civilians[1]))
        assert heard[0] == heard[1]


def test_an_early_final_vote_is_explained() -> None:
    table = Table(4, PmChances())
    table.go_to("standup_1")
    table.match._ends_at = table.clock.now + 1000
    table.remove(table.civilians[0])
    said = table.last(table.imposter, "pm_message")["said"]["text"]
    assert said == everything_said("geronimos")["early_vote"][0]


@pytest.mark.parametrize("gone", [0, 1, 2])
@pytest.mark.parametrize("won", [True, False])
def test_missing_interns_are_only_mentioned_after_a_win(won: bool, gone: int) -> None:
    table = Table(6, replace(QUIET, missing_interns=1))
    table.knows = 3 if won else 0
    missing = table.civilians[:gone]
    table.go_to("round_2")
    table.match._ends_at = table.clock.now + 1000
    table.remove(*missing)
    table.match._ends_at = table.clock.now
    table.go_to("results")
    ending = table.last(table.imposter, "game_over")["result"]["ending"]
    result = table.match.view(table.imposter).result
    assert result and result.ending == ending

    first, *more = ending.split("\n")
    assert first in everything_said("geronimos")["win" if won else "loss"]
    assert len(more) == (won and gone > 0)
    if more:
        assert " and ".join(f"Player {player}" for player in missing) in more[0]


# Deadline moved closer


def table_with_moved_deadline(standup: str) -> Table:
    """A match where the PM has just moved the deadline, in this standup."""
    for seed in range(300):
        table = Table(chances=COMMENTS, seed=seed)
        table.go_to(standup)
        if table.last("p1", "pm_message")["said"]["text"] == DEADLINE:
            return table
    raise AssertionError("The PM never moved the deadline")


@pytest.mark.parametrize(
    ("standup", "after", "normal"),
    [("standup_1", "round_2", 210), ("standup_2", "round_3", 220), ("final_standup", "repair", 90)],
)
def test_the_deadline_moves_closer(standup: str, after: str, normal: int) -> None:
    table = table_with_moved_deadline(standup)
    if after == "repair":
        table.vote(**{table.civilians[0]: table.civilians[1]})
    table.go_to(after)
    started, shorter = table.clock.now, normal * 0.75
    assert table.match.view("p1").ends_at == started + shorter
    assert table.last("p1", "phase_changed")["ends_at"] == started + shorter

    if after == "round_2":  # Halfway is sooner too
        table.wait(shorter / 2 - 0.1)
        assert not table.match.view("p1").imwong.unlocked
        table.wait(0.1)
        assert table.match.view("p1").imwong.unlocked
        table.go_to("round_3")  # Back to normal
        assert table.match.view("p1").ends_at == table.clock.now + 220
    if after == "round_3":
        until = table.match.view(table.imposter).secret_edit_until
        assert until == started + shorter / 2


def test_moving_the_deadline_does_nothing_if_repair_is_skipped() -> None:
    table = table_with_moved_deadline("final_standup")
    table.go_to("results")
    assert "repair" not in [m.get("phase") for m in table.sent["p1"]]
