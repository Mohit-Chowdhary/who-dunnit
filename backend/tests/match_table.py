"""One match without a server, on a fake clock, for testing rules quickly.

Needs the `quick_creation` fixture.
"""

import random
import time
from collections.abc import Sequence
from concurrent.futures import Future
from dataclasses import replace
from functools import cache
from typing import Any, Literal, cast

from app.config import Config, MatchRules, PmChances
from app.match import Match, Settings, Vote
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


QUIET = PmChances(results_comment=0, repair_line=0, coding_callout=0, missing_interns=0)


@cache
def content_for(players: int) -> MatchContent:
    return create_match("geronimos", players, seed=players, rules=MatchRules())


class Table:
    """A match, its clock, and everything each player has been sent."""

    def __init__(
        self,
        players: int = 6,
        chances: PmChances = QUIET,
        company: CompanyName | Literal["random"] = "geronimos",
        seed: int = 7,
    ) -> None:
        self.content = content_for(players)
        self.clock = FakeClock()
        self.players = [f"p{n}" for n in range(1, players + 1)]
        self.sent: dict[str, list[Sent]] = {player: [] for player in self.players}
        self.knows = 3  # How good everyone's code is. 0 crashes
        self.wrong_orders = 0  # How many system tests the last task gets wrong
        self.stuck = False  # The sandbox never answers
        self.match = Match(
            Config(pm=chances),
            self.clock,
            cast(Sandbox, self),
            replace(SETTINGS, company=company),
            {player: f"Player {player}" for player in self.players},
            random.Random(seed).getrandbits(64),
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
