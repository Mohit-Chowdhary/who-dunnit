"""What players can send during a match, and everything a match can tell them."""

from dataclasses import dataclass
from typing import Literal

from pydantic import Base64Bytes, BaseModel, ConfigDict

from app.packs import CompanyName

MatchPhase = Literal["briefing", "round_1", "standup_1"]
Role = Literal["civilian", "imposter"]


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
    """Run your code against the 2 visible tests."""

    type: Literal["run_tests"]
    task: str


Action = TaskEdit | RunTests


# Sent to players


class _Sent(BaseModel):
    """Marks every field as always present, so the frontend can rely on `type`."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class VisibleTest(_Sent):
    """A test as text, such as `order_cost(11, 2)` and `20`."""

    call: str
    answer: str


class TaskView(_Sent):
    """Your task. `code` is the whole Yjs document in base64, with its text under "code"."""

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


class StandupView(_Sent):
    scores: list[TaskScore]


class MatchView(_Sent):
    """Everything one player may know about the match right now."""

    phase: MatchPhase
    ends_at: float | None  # Unix seconds. None if the phase has no timer
    company: CompanyName
    role: Role
    task: TaskView | None  # None until round 1
    standup: StandupView | None  # None outside standups


class PhaseChanged(_Sent):
    type: Literal["phase_changed"] = "phase_changed"
    phase: MatchPhase
    ends_at: float | None  # Unix seconds


class YourRole(_Sent):
    type: Literal["your_role"] = "your_role"
    role: Role


class YourTask(_Sent):
    """Sent when a round starts."""

    type: Literal["your_task"] = "your_task"
    task: TaskView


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


class StandupData(_Sent):
    type: Literal["standup_data"] = "standup_data"
    standup: StandupView


MatchMessage = PhaseChanged | YourRole | YourTask | CodeSaved | TestResult | StandupData
