import logging
import random
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass

from app.config import Config
from app.errors import ErrorCode, GameError
from app.match._code import SharedCode
from app.match._messages import (
    Action,
    CodeSaved,
    MatchMessage,
    MatchPhase,
    MatchView,
    PhaseChanged,
    Role,
    Settings,
    StandupData,
    StandupView,
    TaskEdit,
    TaskScore,
    TaskView,
    TestOutcome,
    TestResult,
    VisibleTest,
    YourRole,
    YourTask,
)
from app.packs import (
    CompanyName,
    MatchContent,
    TaskContent,
    Test,
    Value,
    create_match,
    is_correct,
)
from app.sandbox import Run, Sandbox

log = logging.getLogger(__name__)

LONGEST_SHOWN = 500  # Characters of a returned value
COMPANIES: tuple[CompanyName, ...] = ("geronimos", "mvideo", "blaute")

_creators = ThreadPoolExecutor(2, "create-match")  # Creating a match is too slow for the event loop


@dataclass
class _PlayerTask:
    """A player's task and how it's going."""

    content: TaskContent
    code: SharedCode
    passed: int = 0  # At the last standup
    last_run: float = float("-inf")
    running: Future[Run] | None = None


@dataclass
class _Scoring:
    """All 10 tests running for everyone, after a round's time is up."""

    give_up_at: float
    runs: dict[str, Future[Run]]  # By player


class Match:
    """One match. Nothing here waits: `move_time_forward` picks up whatever has finished.

    Everything a player is told goes through `send` or `view`, so this is the only place that
    decides who can see what.
    """

    def __init__(
        self,
        config: Config,
        clock: Callable[[], float],
        sandbox: Sandbox,
        settings: Settings,
        players: Sequence[str],
        seed: int,
        send: Callable[[str, MatchMessage], None],
    ) -> None:
        self._config = config
        self._clock = clock
        self._sandbox = sandbox
        self._settings = settings
        self._players = list(players)
        self._send = send

        rng = random.Random(seed)
        self._imposter = rng.choice(self._players)
        self._company = rng.choice(COMPANIES) if settings.company == "random" else settings.company
        self._creating: Future[MatchContent] = _creators.submit(
            create_match, self._company, len(players), rng.getrandbits(64), config.match
        )
        self._tasks: dict[str, _PlayerTask] = {}  # By player. Empty until round 1
        self._scoring: _Scoring | None = None
        self._phase: MatchPhase = "briefing"
        self._ends_at: float | None = clock() + config.timers.briefing
        for player in self._players:
            self._send(player, YourRole(role=self._role(player)))
        self._announce_phase()

    @property
    def phase(self) -> MatchPhase:
        return self._phase

    def handle(self, player: str, action: Action) -> None:
        """Do something a player asked for, or raise GameError."""
        self.move_time_forward()
        task = self._editable_task(player, action.task)
        if isinstance(action, TaskEdit):
            task.code.edit(action.update)
            self._send(player, CodeSaved(task=task.content.name, state=task.code.state))
        else:
            self._run_visible_tests(task)

    def move_time_forward(self) -> None:
        """Change phase if it's time, and pass on finished test runs. Call this often."""
        if self._phase == "briefing" and self._time_is_up() and self._creating.done():
            self._start_round_1(self._creating.result())
        elif self._phase == "round_1":
            if self._time_is_up():
                self._score_round()
            else:
                self._pass_on_test_results()

    def view(self, player: str) -> MatchView:
        """Everything this player may see right now."""
        self.move_time_forward()
        return MatchView(
            phase=self._phase,
            ends_at=self._ends_at,
            company=self._company,
            role=self._role(player),
            task=self._task_view(player) if self._tasks else None,
            standup=self._standup_view() if self._phase == "standup_1" else None,
        )

    # Phases

    def _time_is_up(self) -> bool:
        return self._ends_at is not None and self._clock() >= self._ends_at

    def _enter(self, phase: MatchPhase, lasts: float | None) -> None:
        self._phase = phase
        self._ends_at = None if lasts is None else self._clock() + lasts
        self._announce_phase()

    def _announce_phase(self) -> None:
        for player in self._players:
            self._send(player, PhaseChanged(phase=self._phase, ends_at=self._ends_at))

    def _start_round_1(self, content: MatchContent) -> None:
        for player, name in zip(self._players, content.played, strict=True):
            task = content.task(name)
            self._tasks[player] = _PlayerTask(task, SharedCode(task.starter_code, self._config.web))
        self._enter("round_1", self._settings.round_1)
        for player in self._players:
            self._send(player, YourTask(task=self._task_view(player)))

    def _score_round(self) -> None:
        """Editing is already locked, because time is up. Move on once every score is in."""
        if self._scoring is None:
            runs = {}
            for player, task in self._tasks.items():
                task.running = None  # Nobody needs the result any more
                runs[player] = self._test(task, task.content.tests)
            self._scoring = _Scoring(self._clock() + self._config.match.scoring_time, runs)

        runs = self._scoring.runs
        if not all(run.done() for run in runs.values()):
            if self._clock() < self._scoring.give_up_at:
                return
            log.error("Scoring took too long, so unfinished runs count as failed")
        for player, task in self._tasks.items():
            run = runs[player]
            task.passed = sum(_passes(run.result(), task.content.tests)) if run.done() else 0
            run.cancel()
        self._scoring = None
        # Ticket 05 adds this standup's timer and everything after it
        self._enter("standup_1", None)
        for player in self._players:
            self._send(player, StandupData(standup=self._standup_view()))

    # Running code

    def _test(self, task: _PlayerTask, tests: Sequence[Test]) -> Future[Run]:
        """Only the inputs are sent, never the answers."""
        return self._sandbox.run(task.code.text, task.content.name, [t.inputs for t in tests])

    def _run_visible_tests(self, task: _PlayerTask) -> None:
        now = self._clock()
        if task.running or now < task.last_run + self._config.web.run_tests_cooldown:
            raise GameError(ErrorCode.TOO_FAST, "Wait a moment before running the tests again.")
        task.last_run = now
        task.running = self._test(task, task.content.visible_tests(1))

    def _pass_on_test_results(self) -> None:
        for player, task in self._tasks.items():
            if task.running is None or not task.running.done():
                continue
            run, task.running = task.running.result(), None
            passes = _passes(run, task.content.visible_tests(1))
            results = [
                TestOutcome(
                    passed=passed,
                    returned=None if result.error else repr(result.value)[:LONGEST_SHOWN],
                    error=result.error,
                )
                for passed, result in zip(passes, run.results, strict=True)
            ]
            self._send(
                player, TestResult(task=task.content.name, results=results, printed=run.printed)
            )

    # Who can see and do what

    def _role(self, player: str) -> Role:
        return "imposter" if player == self._imposter else "civilian"

    def _editable_task(self, player: str, name: str) -> _PlayerTask:
        if self._phase != "round_1" or self._time_is_up():
            raise GameError(ErrorCode.NOT_NOW, "Code can't be changed or tested right now.")
        task = self._tasks[player]
        if task.content.name != name:  # Says the same whether or not the task exists
            raise GameError(ErrorCode.NOT_NOW, "That isn't your task.")
        return task

    def _task_view(self, player: str) -> TaskView:
        task = self._tasks[player]
        return TaskView(
            name=task.content.name,
            requirements=task.content.requirements(1),
            starter_code=task.content.starter_code,
            tests=[
                VisibleTest(call=_call(task.content.name, test.inputs), answer=repr(test.answer))
                for test in task.content.visible_tests(1)
            ],
            code=task.code.document,
            editable=self._phase == "round_1" and not self._time_is_up(),
        )

    def _standup_view(self) -> StandupView:
        return StandupView(
            scores=[
                TaskScore(
                    player_id=player,
                    task=task.content.name,
                    requirements=task.content.requirements(1),
                    passed=task.passed,
                    total=len(task.content.tests),
                )
                for player, task in self._tasks.items()
            ]
        )


def _passes(run: Run, tests: Sequence[Test]) -> list[bool]:
    return [
        result.error is None and is_correct(result.value, test.answer)
        for result, test in zip(run.results, tests, strict=True)
    ]


def _call(name: str, inputs: Sequence[Value]) -> str:
    return f"{name}({', '.join(map(repr, inputs))})"
