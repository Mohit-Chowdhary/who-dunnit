"""What players can send during a match, and everything a match can tell them."""

from dataclasses import dataclass
from typing import Literal

from pydantic import Base64Bytes, BaseModel, ConfigDict, NonNegativeInt

from app.packs import CompanyName

MatchPhase = Literal[
    "briefing",
    "round_1",
    "standup_1",
    "round_2",
    "standup_2",
    "round_3",
    "final_standup",
    "repair",
    "system_tests",
    "early_final_vote",
    "results",
]
Role = Literal["civilian", "imposter"]
PlayerStatus = Literal["connected", "reconnecting", "removed", "voted_out"]
Winner = Literal["civilians", "imposter"]
Reason = Literal["system_tests", "early_vote", "imposter_left", "too_few_players"]


@dataclass(frozen=True)
class Settings:
    """What the host can change. Times are in seconds."""

    round_1: int
    standup_1: int
    round_2: int
    standup_2: int
    round_3: int
    final_standup: int
    repair: int
    company: Literal["random", "geronimos", "mvideo", "blaute"]


# Sent by players


class TaskEdit(BaseModel):
    """An edit to code you may change, as a Yjs update in base64."""

    type: Literal["task_edit"]
    task: str
    update: Base64Bytes


class RunTests(BaseModel):
    """Run a task you may edit against its 2 visible tests."""

    type: Literal["run_tests"]
    task: str


class Cursor(BaseModel):
    """Where your cursor is in an opened task, counted in characters as JavaScript does.

    The selection runs from `anchor` to `head`. They're the same if nothing is selected.
    """

    type: Literal["cursor"]
    task: str
    anchor: NonNegativeInt
    head: NonNegativeInt


class Vote(BaseModel):
    """Vote a player out, or skip with null. Replaces your earlier vote."""

    type: Literal["vote"]
    target: str | None


class AskImwong(BaseModel):
    """Ask imwong about a task you may edit. You get one answer in each round and in repair."""

    type: Literal["ask_imwong"]
    task: str


class ViewTarget(BaseModel):
    """The imposter reads a player's private code, before using the secret edit on it."""

    type: Literal["view_target"]
    target: str


class SecretEdit(BaseModel):
    """The imposter replaces one line of a player's private code. Works once.

    Lines are counted from 1 and split at "\\n". Refused if the line isn't `old_text` any more.
    """

    type: Literal["secret_edit"]
    target: str
    line: int
    old_text: str
    new_text: str


Action = TaskEdit | RunTests | Cursor | Vote | AskImwong | ViewTarget | SecretEdit


# Sent to players


class _Sent(BaseModel):
    """Marks every field as always present, so the frontend can rely on `type`."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class VisibleTest(_Sent):
    """A test as text, such as `order_cost(11, 2)` and `20`."""

    call: str
    answer: str


class TaskView(_Sent):
    """A task you can see. `code` is its whole Yjs document in base64, with its text in "code"."""

    name: str
    requirements: list[str]
    starter_code: str
    tests: list[VisibleTest]
    code: str
    editable: bool


class TestOutcome(_Sent):
    """How one visible test went. `returned` is null if the code crashed or was stopped."""

    passed: bool
    returned: str | None
    error: str | None


class TaskScore(_Sent):
    """How one player's task is going, as everyone sees it at a standup."""

    player_id: str
    task: str
    requirements: list[str]
    passed: int
    total: int
    code: str | None  # Plain text. None until standup 2


class StandupView(_Sent):
    scores: list[TaskScore]  # Empty if the match never reached round 1


class MyVote(_Sent):
    """Your own vote. `target` is null if you skipped."""

    target: str | None


class FinishedTask(_Sent):
    """A task with both of its twists, shown once the match is over."""

    player_id: str
    task: str
    requirements: list[str]


class SecretEditMade(_Sent):
    """What the imposter secretly changed, shown once the match is over."""

    player_id: str  # The victim
    task: str
    line: int
    old_text: str
    new_text: str


class ResultView(_Sent):
    winner: Winner
    reason: Reason
    imposter: str
    orders: list[bool] | None  # Which system tests passed. None if they never ran
    orders_to_win: int
    tasks: list[FinishedTask]  # Empty if the match never reached round 1
    secret_edit: SecretEditMade | None  # None if the imposter never used it
    ending: str  # From the PM. Can have more than one line


class PmSaid(_Sent):
    """What the PM says. `text` can have more than one line."""

    text: str
    rule: str | None  # Your task's new rule in plain words, when there is one


class ImwongAnswer(_Sent):
    task: str
    message: str
    code: str  # The whole function, ready to copy


class ImwongView(_Sent):
    unlocked: bool
    can_ask: bool  # Whether you have an answer left in this phase
    answer: ImwongAnswer | None  # Your latest one


class MatchView(_Sent):
    """Everything one player may know about the match right now."""

    phase: MatchPhase
    ends_at: float | None  # Unix seconds. None if the phase has no timer
    company: CompanyName
    role: Role
    task: TaskView | None  # None until round 1, and once your task has been opened
    opened_tasks: list[TaskView]
    standup: StandupView | None  # None outside standups and the early final vote
    my_vote: MyVote | None  # None if you haven't voted in this standup
    result: ResultView | None  # None until the results
    pm: PmSaid | None  # The last thing the PM told you, apart from callouts
    imwong: ImwongView
    next_twist: str | None  # Imposter only: the next rule for your own task
    secret_edit_until: float | None  # Imposter only: Unix seconds. None if you can't use it


class PhaseChanged(_Sent):
    """Also sent with the same phase if its end moves."""

    type: Literal["phase_changed"] = "phase_changed"
    phase: MatchPhase
    ends_at: float | None  # Unix seconds


class YourRole(_Sent):
    type: Literal["your_role"] = "your_role"
    role: Role


class YourTask(_Sent):
    """Your private task. Sent when a round or repair starts."""

    type: Literal["your_task"] = "your_task"
    task: TaskView


class TaskOpened(_Sent):
    """Sent when a task opens, and again for each opened task when a round or repair starts."""

    type: Literal["task_opened"] = "task_opened"
    task: TaskView


class TaskEdited(_Sent):
    """An edit to a task you can see that you didn't make, as a Yjs update in base64."""

    type: Literal["task_edit"] = "task_edit"
    task: str
    update: str


class CursorMoved(_Sent):
    """Someone else's only cursor. See `Cursor`."""

    type: Literal["cursor"] = "cursor"
    task: str
    player_id: str
    anchor: int
    head: int


class PlayerStatusChanged(_Sent):
    type: Literal["player_status"] = "player_status"
    player_id: str
    status: PlayerStatus


class CodeSaved(_Sent):
    """The server has your edit. `state` is its Yjs state vector in base64.

    If your copy has anything beyond `state`, an edit went missing, so send it again.
    """

    type: Literal["code_saved"] = "code_saved"
    task: str
    state: str


class TestResult(_Sent):
    """What happened when you ran the visible tests, in the same order as they're shown."""

    type: Literal["test_result"] = "test_result"
    task: str
    results: list[TestOutcome]
    printed: str


class PmMessage(_Sent):
    """The PM says something to you. A callout is a passing joke, so it doesn't replace `said`."""

    type: Literal["pm_message"] = "pm_message"
    said: PmSaid
    callout: bool


class ImwongUnlocked(_Sent):
    type: Literal["imwong_unlocked"] = "imwong_unlocked"


class ImwongAnswered(_Sent):
    type: Literal["imwong_answer"] = "imwong_answer"
    answer: ImwongAnswer


class TwistPeek(_Sent):
    """Imposter only: the next rule for your own task, one round early."""

    type: Literal["twist_peek"] = "twist_peek"
    task: str
    rule: str


class SecretEditTools(_Sent):
    """Imposter only: until when you can use the secret edit. Null once you've used it."""

    type: Literal["secret_edit_tools"] = "secret_edit_tools"
    until: float | None  # Unix seconds


class TargetCode(_Sent):
    """Imposter only: the code you asked to see, as plain text."""

    type: Literal["target_code"] = "target_code"
    player_id: str
    task: str
    code: str


class StandupData(_Sent):
    type: Literal["standup_data"] = "standup_data"
    standup: StandupView


class VoteResult(_Sent):
    """Who is out, or null for nobody. Never says whether they were the imposter."""

    type: Literal["vote_result"] = "vote_result"
    out: str | None


class GameOver(_Sent):
    type: Literal["game_over"] = "game_over"
    result: ResultView


MatchMessage = (
    PhaseChanged
    | PlayerStatusChanged
    | YourRole
    | YourTask
    | TaskOpened
    | TaskEdited
    | CursorMoved
    | CodeSaved
    | TestResult
    | PmMessage
    | ImwongUnlocked
    | ImwongAnswered
    | TwistPeek
    | SecretEditTools
    | TargetCode
    | StandupData
    | VoteResult
    | GameOver
)
