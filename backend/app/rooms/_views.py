"""What rooms tells other modules. Safe to send to anyone in the room: no tokens or IPs."""

from dataclasses import dataclass
from typing import Literal

from app.match import MatchPhase, Settings

Phase = Literal["lobby"] | MatchPhase
PlayerStatus = Literal["connected", "reconnecting"]


@dataclass(frozen=True)
class PlayerView:
    """One player, as everyone in the room sees them."""

    player_id: str
    nickname: str
    status: PlayerStatus


@dataclass(frozen=True)
class RoomView:
    """A room, as everyone in it sees it. Players are in the order they joined."""

    room_id: str
    phase: Phase
    host: str
    players: list[PlayerView]
    settings: Settings
    expires_at: float | None  # Unix seconds. None once the match has started


@dataclass(frozen=True)
class Seat:
    """Which player you are, and the room you're in."""

    player_id: str
    room: RoomView
