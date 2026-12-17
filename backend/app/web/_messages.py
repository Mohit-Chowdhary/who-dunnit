"""The shape of everything sent to and from the browser. The contract file is made from these."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from app.config import TimerRanges
from app.errors import ErrorCode
from app.match import Action, MatchMessage, MatchView
from app.rooms import RoomView, Seat


class _Sent(BaseModel):
    """Marks every field as always present, so the frontend can rely on `type`."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class CreateRequest(BaseModel):
    nickname: str


class JoinRequest(BaseModel):
    room_id: str
    nickname: str


class CreateResponse(_Sent):
    room_id: str
    expires_at: float | None  # Unix seconds. None if you're already in a started match


class MeResponse(_Sent):
    """`seat` is null if you're not in a room."""

    seat: Seat | None


class Success(_Sent):
    success: Literal[True] = True


class ErrorResponse(_Sent):
    error: ErrorCode
    message: str


class StateSync(_Sent):
    """Everything you may see. Sent on every connect."""

    type: Literal["state_sync"] = "state_sync"
    server_time: float  # Unix seconds, for working out how long is left
    player_id: str
    room: RoomView
    timer_ranges: TimerRanges
    min_players: int
    match: MatchView | None  # None in the lobby


class RoomUpdated(_Sent):
    """Sent to everyone in the room when anything about it changes."""

    type: Literal["room_updated"] = "room_updated"
    room: RoomView


class ErrorMessage(_Sent):
    """Something you sent was refused."""

    type: Literal["error"] = "error"
    error: ErrorCode
    message: str


ServerMessage = StateSync | RoomUpdated | ErrorMessage | MatchMessage
PlayerMessage = TypeAdapter[Action](Annotated[Action, Field(discriminator="type")])
