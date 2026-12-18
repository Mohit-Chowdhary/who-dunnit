import logging
import random
from base64 import b64encode
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field

from app.config import Config
from app.errors import ErrorCode, GameError
from app.imwong import answer
from app.match._code import SharedCode
from app.match._messages import (
    Action,
    AskImwong,
    CodeSaved,
    Cursor,
    CursorMoved,
    FinishedTask,
    GameOver,
    ImwongAnswer,
    ImwongAnswered,
    ImwongUnlocked,
    ImwongView,
    MatchMessage,
    MatchPhase,
    MatchView,
    MyVote,
    PhaseChanged,
    PlayerStatus,
    PlayerStatusChanged,
    PmMessage,
    PmSaid,
    Reason,
    ResultView,
    Role,
    RunTests,
    SecretEdit,
    SecretEditMade,
    SecretEditTools,
    Settings,
    StandupData,
    StandupView,
    TargetCode,
    TaskEdit,
    TaskEdited,
    TaskOpened,
    TaskScore,
    TaskView,
    TestOutcome,
    TestResult,
    TwistPeek,
    ViewTarget,
    VisibleTest,
    Vote,
    VoteResult,
    Winner,
    YourRole,
    YourTask,
)
from app.match._system_tests import SystemTests
from app.packs import (
    CompanyName,
    MatchContent,
    TaskContent,
    Test,
    Value,
    create_match,
    is_correct,
)
from app.pm import Moment, Pm
from app.sandbox import Run, Sandbox

log = logging.getLogger(__name__)

LONGEST_SHOWN = 500  # Characters of a returned value
COMPANIES: tuple[CompanyName, ...] = ("geronimos", "mvideo", "blaute")

# Which round's requirements and visible tests each phase uses
ROUND: dict[MatchPhase, int] = {
    "round_1": 1,
    "standup_1": 1,
    "early_final_vote": 1,
    "round_2": 2,
    "standup_2": 2,
    "round_3": 3,
    "final_standup": 3,
    "repair": 3,
    "system_tests": 3,
    "results": 3,
}
ROUNDS: tuple[MatchPhase, ...] = ("round_1", "round_2", "round_3")
CODING: tuple[MatchPhase, ...] = (*ROUNDS, "repair")
CODE_SHOWN: tuple[MatchPhase, ...] = ("standup_2", "final_standup")
VOTES: tuple[MatchPhase, ...] = (*CODE_SHOWN, "early_final_vote")
STANDUPS: tuple[MatchPhase, ...] = ("standup_1", *VOTES)
UNFINISHED: tuple[MatchPhase, ...] = ("briefing", "round_1", "standup_1")
AFTER_FINAL_VOTE: tuple[MatchPhase, ...] = ("repair", "system_tests", "results")

_creators = ThreadPoolExecutor(2, "create-match")  # Creating a match is too slow for the event loop


@dataclass
class _PlayerTask:
    """A player's task and how it's going."""

    content: TaskContent
    code: SharedCode
    is_open: bool = False
    passed: int = 0  # At the last standup
    passed_by_now: int = 0  # The same, without any tests for twists that haven't arrived


@dataclass
class _TestRun:
    """A player running the visible tests of a task."""

    task: _PlayerTask
    tests: list[Test]
    run: Future[Run]


@dataclass
class _Player:
    disconnected_at: float | None = None
    out: PlayerStatus | None = None  # Removed or voted out. Never changes back
    last_run: float = float("-inf")
    testing: _TestRun | None = None
    pm: PmSaid | None = None
    imwong_used: set[MatchPhase] = field(default_factory=set)
    imwong: ImwongAnswer | None = None

    @property
    def status(self) -> PlayerStatus:
        return self.out or ("connected" if self.disconnected_at is None else "reconnecting")


@dataclass
class _Scoring:
    """All 10 tests running for everyone, after a round's time is up."""

    give_up_at: float
    runs: dict[str, Future[Run]]  # By the task's owner


@dataclass
class _Deciding:
    """The system tests running."""

    give_up_at: float
    tests: SystemTests


@dataclass
class _Result:
    winner: Winner
    reason: Reason
    orders: list[bool] | None
    ending: str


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
        players: Mapping[str, str],
        seed: int,
        send: Callable[[str, MatchMessage], None],
    ) -> None:
        """`players` gives everyone's nickname by their ID."""
        self._config = config
        self._clock = clock
        self._sandbox = sandbox
        self._settings = settings
        self._names = dict(players)
        self._players = {player: _Player() for player in players}
        self._send = send

        rng = random.Random(seed)
        self._imposter = rng.choice(list(players))
        self._company = rng.choice(COMPANIES) if settings.company == "random" else settings.company
        self._creating: Future[MatchContent] = _creators.submit(
            create_match, self._company, len(players), rng.getrandbits(64), config.match
        )
        self._rng = random.Random(rng.getrandbits(64))  # For imwong and callouts
        self._pm = Pm(self._company, random.Random(rng.getrandbits(64)), config.pm)
        self._tasks: dict[str, _PlayerTask] = {}  # By owner. Empty until round 1
        self._scoring: _Scoring | None = None
        self._too_few_left = False  # Go to an early final vote after scoring round 1
        self._votes: dict[str, str | None] = {}  # In this standup, by voter. None is a skip
        self._deciding: _Deciding | None = None
        self._result: _Result | None = None
        self._deadline_cut = False  # The next timer is shorter. Decided at every standup
        self._halfway_at = float("inf")  # In this phase
        self._imwong_unlocked = False
        self._secret_edit: SecretEditMade | None = None
        self._callout: tuple[float, str] | None = None  # When, and what
        self._phase: MatchPhase = "briefing"
        self._ends_at: float | None = clock() + config.timers.briefing
        for player in self._players:
            self._send(player, YourRole(role=self._role(player)))
        self._announce_phase()
        self._pm_says("briefing")

    @property
    def phase(self) -> MatchPhase:
        return self._phase

    def status(self, player: str) -> PlayerStatus:
        return self._players[player].status

    def set_connected(self, player: str, connected: bool) -> None:
        """Their live connection opened or closed. They're removed if it stays closed too long."""
        self.move_time_forward()
        person = self._players[player]
        if connected == (person.disconnected_at is None):
            return
        person.disconnected_at = None if connected else self._clock()
        if not person.out:
            self._announce_status(player)

    def handle(self, player: str, action: Action) -> None:
        """Do something a player asked for, or raise GameError."""
        self.move_time_forward()
        match action:
            case TaskEdit():
                self._edit(player, action)
            case RunTests():
                self._run_visible_tests(player, self._editable_task(player, action.task))
            case Cursor():
                self._move_cursor(player, action)
            case Vote():
                self._vote(player, action.target)
            case AskImwong():
                self._ask_imwong(player, action.task)
            case ViewTarget():
                self._view_target(player, action.target)
            case SecretEdit():
                self._edit_secretly(player, action)

    def move_time_forward(self) -> None:
        """Do whatever is due: remove missing players, change phase, pass on finished test runs.

        Call this often.
        """
        self._remove_missing_players()
        self._unlock_imwong()
        if self._deciding:
            self._finish_system_tests(self._deciding)
        elif not self._time_is_up():
            self._pass_on_test_results()
            self._call_out()
        elif self._phase == "briefing":
            if self._creating.done():
                self._create_tasks(self._creating.result())
                self._start_coding("round_1", self._settings.round_1)
        elif self._phase in ROUNDS:
            self._score_round()
        elif self._phase == "standup_1":
            self._start_coding("round_2", self._settings.round_2)
        elif self._phase == "repair":
            self._start_system_tests()
        else:
            self._finish_vote()

    def view(self, player: str) -> MatchView:
        """Everything this player may see right now."""
        self.move_time_forward()
        mine = self._tasks.get(player)
        return MatchView(
            phase=self._phase,
            ends_at=self._ends_at,
            company=self._company,
            role=self._role(player),
            task=self._task_view(player, mine) if mine and not mine.is_open else None,
            opened_tasks=[self._task_view(player, task) for task in self._opened_tasks()],
            standup=self._standup_view() if self._phase in STANDUPS else None,
            my_vote=MyVote(target=self._votes[player]) if player in self._votes else None,
            result=self._result_view(self._result) if self._result else None,
            pm=self._players[player].pm,
            imwong=ImwongView(
                unlocked=self._imwong_unlocked,
                can_ask=self._may_ask_imwong(player),
                answer=self._players[player].imwong,
            ),
            next_twist=self._next_twist(player),
            secret_edit_until=self._halfway_at if self._may_edit_secretly(player) else None,
        )

    # Telling players things

    def _present(self) -> list[str]:
        """Everyone still in the match, including voted-out players, who can watch."""
        return [p for p, person in self._players.items() if person.out != "removed"]

    def _tell_everyone(self, message: MatchMessage, but: str | None = None) -> None:
        for player in self._present():
            if player != but:
                self._send(player, message)

    def _announce_phase(self) -> None:
        self._tell_everyone(PhaseChanged(phase=self._phase, ends_at=self._ends_at))

    def _announce_status(self, player: str) -> None:
        self._tell_everyone(PlayerStatusChanged(player_id=player, status=self.status(player)))

    def _announce_opened(self, task: _PlayerTask) -> None:
        for player in self._present():
            self._send(player, TaskOpened(task=self._task_view(player, task)))

    def _pm_says(self, moment: Moment) -> bool:
        """Maybe say something to everyone. Returns whether it moves the deadline closer.

        A twist comes with the new rule for each player's own task.
        """
        line = self._pm.say(moment)
        if line is None:
            return False
        for player in self._present():
            rule = None
            if moment == "twist":
                rule = self._tasks[player].content.new_rule(ROUND[self._phase])
            said = PmSaid(text=line.text, rule=rule)
            self._players[player].pm = said
            self._send(player, PmMessage(said=said, callout=False))
        return line.moves_deadline

    def _plan_callout(self, lasts: float) -> None:
        """Maybe have the PM joke at some moment in this round."""
        if line := self._pm.say("coding_callout"):
            self._callout = (self._clock() + self._rng.random() * lasts, line.text)

    def _call_out(self) -> None:
        if self._callout and self._clock() >= self._callout[0]:
            said = PmSaid(text=self._callout[1], rule=None)
            self._callout = None
            self._tell_everyone(PmMessage(said=said, callout=True))

    # Phases

    def _time_is_up(self) -> bool:
        return self._ends_at is not None and self._clock() >= self._ends_at

    def _enter(self, phase: MatchPhase, lasts: float | None) -> None:
        self._phase = phase
        self._ends_at = None if lasts is None else self._clock() + lasts
        self._halfway_at = self._clock() + (lasts or 0) * self._config.match.halfway
        self._votes.clear()
        self._callout = None
        self._announce_phase()
        if phase in STANDUPS:
            self._tell_everyone(StandupData(standup=self._standup_view()))
        if phase == "early_final_vote":
            self._pm_says("early_vote")
        elif phase in STANDUPS:
            self._deadline_cut = self._pm_says(self._how_it_went())

    def _how_it_went(self) -> Moment:
        """Only counts tests that correct code could pass by now."""
        passed = sum(task.passed_by_now for task in self._tasks.values())
        possible = sum(
            len(task.content.passable_tests(ROUND[self._phase])) for task in self._tasks.values()
        )
        is_bad = passed < possible * self._config.pm.bad_results_below
        return "bad_results" if is_bad else "good_results"

    def _create_tasks(self, content: MatchContent) -> None:
        for player, name in zip(self._players, content.played, strict=True):
            task = content.task(name)
            code = SharedCode(task.starter_code, self._config.web)
            self._tasks[player] = _PlayerTask(task, code, self.status(player) == "removed")

    def _start_coding(self, phase: MatchPhase, lasts: float) -> None:
        """Start a round or repair, and give everyone its tasks."""
        if self._deadline_cut:
            lasts *= self._config.match.closer_deadline
        self._enter(phase, lasts)
        for player in self._present():
            if not self._tasks[player].is_open:
                self._send(player, YourTask(task=self._task_view(player, self._tasks[player])))
        for task in self._opened_tasks():
            self._announce_opened(task)

        if phase == "repair":
            self._pm_says("repair")
        elif phase != "round_1":
            self._pm_says("twist")
        if phase in ("round_1", "round_3"):
            self._plan_callout(lasts)
        if rule := self._next_twist(self._imposter):
            name = self._tasks[self._imposter].content.name
            self._send(self._imposter, TwistPeek(task=name, rule=rule))
        if self._may_edit_secretly(self._imposter):
            self._send(self._imposter, SecretEditTools(until=self._halfway_at))

    def _score_round(self) -> None:
        """Editing is already locked, because time is up. Move on once every score is in."""
        if self._scoring is None:
            self._drop_test_runs()
            runs = {
                owner: self._test(task, task.content.tests) for owner, task in self._tasks.items()
            }
            self._scoring = _Scoring(self._clock() + self._config.match.scoring_time, runs)

        runs = self._scoring.runs
        if not all(run.done() for run in runs.values()):
            if self._clock() < self._scoring.give_up_at:
                return
            log.error("Scoring took too long, so unfinished runs count as failed")
        for owner, task in self._tasks.items():
            run, tests = runs[owner], task.content.tests
            passes = _passes(run.result(), tests) if run.done() else [False] * len(tests)
            by_now = task.content.passable_tests(ROUND[self._phase])
            task.passed = sum(passes)
            task.passed_by_now = sum(
                passed for passed, test in zip(passes, tests, strict=True) if test in by_now
            )
            run.cancel()
        self._scoring = None
        if self._too_few_left:
            self._enter("early_final_vote", self._settings.final_standup)
        elif self._phase == "round_1":
            self._enter("standup_1", self._settings.standup_1)
        elif self._phase == "round_2":
            self._enter("standup_2", self._settings.standup_2)
        else:
            self._enter("final_standup", self._settings.final_standup)

    def _finish_vote(self) -> None:
        out = _most_voted(self._votes.values())
        self._tell_everyone(VoteResult(out=out))
        if out:
            self._players[out].out = "voted_out"
            self._announce_status(out)
            if out in self._tasks:
                self._tasks[out].is_open = True  # Announced when the next phase starts

        if self._phase == "early_final_vote":
            self._finish("civilians" if out == self._imposter else "imposter", "early_vote")
        elif self._phase == "standup_2":
            self._start_coding("round_3", self._settings.round_3)
        elif self._opened_tasks():
            self._start_coding("repair", self._settings.repair)
        else:
            self._start_system_tests()

    def _start_system_tests(self) -> None:
        self._drop_test_runs()
        task_of = {task.content.name: task for task in self._tasks.values()}
        tests = SystemTests(
            self._creating.result(),
            lambda name, inputs: self._sandbox.run(task_of[name].code.text, name, inputs),
        )
        self._deciding = _Deciding(self._clock() + self._config.match.system_tests_time, tests)
        self._enter("system_tests", None)

    def _finish_system_tests(self, deciding: _Deciding) -> None:
        if not deciding.tests.move_on():
            if self._clock() < deciding.give_up_at:
                return
            log.error("The system tests took too long, so unfinished orders count as failed")
            deciding.tests.stop()
        self._deciding = None
        orders = deciding.tests.passed
        won = sum(orders) >= self._config.match.orders_to_win
        self._finish("civilians" if won else "imposter", "system_tests", orders)

    def _finish(self, winner: Winner, reason: Reason, orders: list[bool] | None = None) -> None:
        self._creating.cancel()
        self._drop_test_runs()
        if self._scoring:
            for run in self._scoring.runs.values():
                run.cancel()
            self._scoring = None
        self._result = _Result(winner, reason, orders, self._ending(winner))
        for person in self._players.values():
            person.pm = None  # The ending takes its place
        self._enter("results", None)
        self._tell_everyone(GameOver(result=self._result_view(self._result)))

    def _ending(self, winner: Winner) -> str:
        line = self._pm.say("win" if winner == "civilians" else "loss")
        assert line, "The PM always has an ending"
        gone = [self._names[p] for p, person in self._players.items() if person.out == "removed"]
        if winner == "civilians" and gone and (more := self._pm.say("missing_interns")):
            return f"{line.text}\n{more.text.replace('{names}', _listed(gone))}"
        return line.text

    # People leaving

    def _remove_missing_players(self) -> None:
        """Remove anyone gone for too long, in the order they left.

        Nobody is removed after the final vote, so they can come back for repair and the results.
        """
        latest = self._clock() - self._config.match.reconnect_time
        missing = [
            (person.disconnected_at, player)
            for player, person in self._players.items()
            if person.disconnected_at is not None and person.disconnected_at <= latest
        ]
        for _, player in sorted(missing):
            if not self._players[player].out and self._phase not in AFTER_FINAL_VOTE:
                self._remove(player)

    def _remove(self, player: str) -> None:
        self._players[player].out = "removed"
        self._players[player].testing = None
        self._votes = {v: t for v, t in self._votes.items() if player not in (v, t)}
        self._announce_status(player)
        if task := self._tasks.get(player):
            task.is_open = True
            self._announce_opened(task)

        rules, active = self._config.match, self._active()
        if player == self._imposter:
            self._finish("civilians", "imposter_left")
        elif len(active) <= rules.too_few_players:
            self._finish("imposter", "too_few_players")
        elif len(active) == rules.early_vote_players and self._phase in UNFINISHED:
            self._cut_short()

    def _cut_short(self) -> None:
        """Go to an early final vote. Round 1 ends now, and its code is scored first."""
        if self._phase != "round_1":
            self._creating.cancel()
            self._enter("early_final_vote", self._settings.final_standup)
            return
        self._too_few_left = True
        if not self._time_is_up():
            self._ends_at = self._clock()
            self._announce_phase()

    # What players do

    def _edit(self, player: str, edit: TaskEdit) -> None:
        task = self._editable_task(player, edit.task)
        task.code.edit(edit.update)
        self._send(player, CodeSaved(task=task.content.name, state=task.code.state))
        if task.is_open:
            update = b64encode(edit.update).decode()
            self._tell_everyone(TaskEdited(task=task.content.name, update=update), but=player)

    def _move_cursor(self, player: str, cursor: Cursor) -> None:
        if not self._editable_task(player, cursor.task).is_open:
            raise GameError(ErrorCode.NOT_NOW, "Only opened tasks show cursors.")
        furthest = self._config.web.code_size
        moved = CursorMoved(
            task=cursor.task,
            player_id=player,
            anchor=min(cursor.anchor, furthest),
            head=min(cursor.head, furthest),
        )
        self._tell_everyone(moved, but=player)

    def _vote(self, player: str, target: str | None) -> None:
        if self._phase not in VOTES or self._time_is_up():
            raise GameError(ErrorCode.NOT_NOW, "There's no vote right now.")
        if player not in self._active():
            raise GameError(ErrorCode.NOT_NOW, "You're out, so you can't vote.")
        if target == player:
            raise GameError(ErrorCode.BAD_INPUT, "You can't vote for yourself.")
        if target is not None and target not in self._active():
            raise GameError(ErrorCode.BAD_INPUT, "You can't vote for that player.")
        self._votes[player] = target

    # imwong

    def _unlock_imwong(self) -> None:
        if self._imwong_unlocked or self._phase != "round_2":
            return
        if self._clock() >= self._halfway_at:
            self._imwong_unlocked = True
            self._tell_everyone(ImwongUnlocked())
            self._pm_says("imwong")

    def _may_ask_imwong(self, player: str) -> bool:
        person = self._players[player]
        return (
            self._imwong_unlocked
            and self._phase in CODING
            and not self._time_is_up()
            and not person.out
            and self._phase not in person.imwong_used
        )

    def _ask_imwong(self, player: str, name: str) -> None:
        task = self._editable_task(player, name)
        if not self._imwong_unlocked:
            raise GameError(ErrorCode.NOT_NOW, "imwong isn't here yet.")
        if not self._may_ask_imwong(player):
            raise GameError(ErrorCode.NOT_NOW, "imwong has already answered you this time.")
        chance = self._config.match.imwong_correct_chance
        idea = answer(task.content, ROUND[self._phase], self._rng, chance)
        person = self._players[player]
        person.imwong_used.add(self._phase)
        person.imwong = ImwongAnswer(task=name, message=idea.message, code=idea.code)
        self._send(player, ImwongAnswered(answer=person.imwong))

    # The imposter

    def _next_twist(self, player: str) -> str | None:
        """The next rule for the imposter's own task, one round before everyone else."""
        if player != self._imposter or self._players[player].out or player not in self._tasks:
            return None
        if self._phase not in ("round_1", "standup_1", "round_2", "standup_2"):
            return None
        return self._tasks[player].content.new_rule(ROUND[self._phase] + 1)

    def _may_edit_secretly(self, player: str) -> bool:
        return (
            player == self._imposter
            and not self._players[player].out
            and self._phase == "round_3"
            and self._clock() < self._halfway_at
            and self._secret_edit is None
        )

    def _victim(self, player: str, target: str) -> _PlayerTask:
        """The task the imposter wants to read or change."""
        if not self._may_edit_secretly(player):
            raise GameError(ErrorCode.NOT_NOW, "You can't do that.")
        if target == player or target not in self._active():
            raise GameError(ErrorCode.BAD_INPUT, "Choose another player who's still in the match.")
        return self._tasks[target]

    def _view_target(self, player: str, target: str) -> None:
        task = self._victim(player, target)
        self._send(
            player, TargetCode(player_id=target, task=task.content.name, code=task.code.text)
        )

    def _edit_secretly(self, player: str, edit: SecretEdit) -> None:
        task = self._victim(player, edit.target)
        longest = self._config.match.secret_edit_max_length
        if len(edit.new_text) > longest or "\n" in edit.new_text or "\r" in edit.new_text:
            raise GameError(ErrorCode.BAD_INPUT, f"Write one line of up to {longest} characters.")
        if edit.new_text == edit.old_text:
            raise GameError(ErrorCode.BAD_INPUT, "That wouldn't change anything.")
        update = task.code.replace_line(edit.line, edit.old_text, edit.new_text)
        self._secret_edit = SecretEditMade(
            player_id=edit.target,
            task=task.content.name,
            line=edit.line,
            old_text=edit.old_text,
            new_text=edit.new_text,
        )
        self._send(edit.target, TaskEdited(task=task.content.name, update=update))
        self._send(player, SecretEditTools(until=None))

    # Running code

    def _test(self, task: _PlayerTask, tests: Sequence[Test]) -> Future[Run]:
        """Only the inputs are sent, never the answers."""
        return self._sandbox.run(task.code.text, task.content.name, [t.inputs for t in tests])

    def _run_visible_tests(self, player: str, task: _PlayerTask) -> None:
        now, person = self._clock(), self._players[player]
        if person.testing or now < person.last_run + self._config.web.run_tests_cooldown:
            raise GameError(ErrorCode.TOO_FAST, "Wait a moment before running the tests again.")
        person.last_run = now
        tests = task.content.visible_tests(ROUND[self._phase])
        person.testing = _TestRun(task, tests, self._test(task, tests))

    def _pass_on_test_results(self) -> None:
        for player, person in self._players.items():
            testing = person.testing
            if testing is None or not testing.run.done():
                continue
            person.testing = None
            run = testing.run.result()
            results = [
                TestOutcome(
                    passed=passed,
                    returned=None if result.error else repr(result.value)[:LONGEST_SHOWN],
                    error=result.error,
                )
                for passed, result in zip(_passes(run, testing.tests), run.results, strict=True)
            ]
            name = testing.task.content.name
            self._send(player, TestResult(task=name, results=results, printed=run.printed))

    def _drop_test_runs(self) -> None:
        """The phase is over, so nobody needs the results any more."""
        for person in self._players.values():
            person.testing = None

    # Who can see and do what

    def _role(self, player: str) -> Role:
        return "imposter" if player == self._imposter else "civilian"

    def _active(self) -> list[str]:
        return [player for player, person in self._players.items() if not person.out]

    def _opened_tasks(self) -> list[_PlayerTask]:
        return [task for task in self._tasks.values() if task.is_open]

    def _may_edit(self, player: str, task: _PlayerTask) -> bool:
        if self._time_is_up() or self._players[player].out:
            return False
        if self._phase == "repair":
            return task.is_open
        return self._phase in ROUNDS and (task.is_open or task is self._tasks[player])

    def _editable_task(self, player: str, name: str) -> _PlayerTask:
        if self._phase not in CODING or self._time_is_up():
            raise GameError(ErrorCode.NOT_NOW, "Code can't be changed or tested right now.")
        if self._players[player].out:
            raise GameError(ErrorCode.NOT_NOW, "You're out, so you can only watch.")
        for task in self._tasks.values():
            if task.content.name == name and self._may_edit(player, task):
                return task
        if self._phase == "repair":
            raise GameError(ErrorCode.NOT_NOW, "Only opened tasks can be changed now.")
        # Says the same whether or not the task exists
        raise GameError(ErrorCode.NOT_NOW, "That isn't your task.")

    def _task_view(self, player: str, task: _PlayerTask) -> TaskView:
        """Only call this with the player's own task or an opened one."""
        return TaskView(
            name=task.content.name,
            requirements=task.content.requirements(ROUND[self._phase]),
            starter_code=task.content.starter_code,
            tests=[
                VisibleTest(call=_call(task.content.name, test.inputs), answer=repr(test.answer))
                for test in task.content.visible_tests(ROUND[self._phase])
            ],
            code=task.code.document,
            editable=self._may_edit(player, task),
        )

    def _standup_view(self) -> StandupView:
        return StandupView(
            scores=[
                TaskScore(
                    player_id=owner,
                    task=task.content.name,
                    requirements=task.content.requirements(ROUND[self._phase]),
                    passed=task.passed,
                    total=len(task.content.tests),
                    code=task.code.text if self._phase in CODE_SHOWN else None,
                )
                for owner, task in self._tasks.items()
            ]
        )

    def _result_view(self, result: _Result) -> ResultView:
        return ResultView(
            winner=result.winner,
            reason=result.reason,
            imposter=self._imposter,
            orders=result.orders,
            orders_to_win=self._config.match.orders_to_win,
            tasks=[
                FinishedTask(
                    player_id=owner,
                    task=task.content.name,
                    requirements=task.content.requirements(3),
                )
                for owner, task in self._tasks.items()
            ],
            secret_edit=self._secret_edit,
            ending=result.ending,
        )


def _listed(names: Sequence[str]) -> str:
    """Such as "Ann, Bob and Cleo"."""
    *most, last = names
    return f"{', '.join(most)} and {last}" if most else last


def _most_voted(votes: Iterable[str | None]) -> str | None:
    """Who is out. Nobody if there's a tie, skips win or nobody voted."""
    ranked = Counter(votes).most_common(2)
    if not ranked or (len(ranked) == 2 and ranked[0][1] == ranked[1][1]):
        return None
    return ranked[0][0]


def _passes(run: Run, tests: Sequence[Test]) -> list[bool]:
    return [
        result.error is None and is_correct(result.value, test.answer)
        for result, test in zip(run.results, tests, strict=True)
    ]


def _call(name: str, inputs: Sequence[Value]) -> str:
    return f"{name}({', '.join(map(repr, inputs))})"
