"""What rooms tells other modules. Safe to send to anyone in the room: no tokens or IPs."""

from dataclasses import dataclass
from typing import Literal

Company = Literal["random", "geronimos", "mvideo", "blaute"]
Phase = Literal["lobby", "briefing"]
PlayerStatus = Literal["connected", "reconnecting"]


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
    company: Company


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
