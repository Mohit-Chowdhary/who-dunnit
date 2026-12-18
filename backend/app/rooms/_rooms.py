import logging
import random
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field

from app.config import Config, TimerRanges
from app.errors import ErrorCode, GameError
from app.match import Action, Match, MatchMessage, MatchView, PlayerStatus, Settings
from app.rooms._views import PlayerView, RoomView, Seat
from app.sandbox import Sandbox

log = logging.getLogger(__name__)


@dataclass
class _Player:
    player_id: str
    token: str = field(repr=False)  # Never let it reach a log
    nickname: str
    connected: bool = False
    gone: bool = False  # Left a started match or was removed. Others still see their name


@dataclass
class _Room:
    room_id: str
    creator_ip: str = field(repr=False)
    settings: Settings
    expires_at: float  # Moves when the match starts, and again at the results
    empty_since: float | None  # None while anyone is connected
    players: list[_Player] = field(default_factory=list)  # In joining order. The first is the host
    seats_given: int = 0
    match: Match | None = None  # None while in the lobby
    finished: bool = False

    @property
    def started(self) -> bool:
        return self.match is not None

    def add_player(self, token: str, nickname: str) -> None:
        self.seats_given += 1
        self.players.append(_Player(f"p{self.seats_given}", token, nickname))

    def check_if_empty(self, now: float) -> None:
        if any(p.connected for p in self.players):
            self.empty_since = None
        elif self.empty_since is None:
            self.empty_since = now

    def status(self, player: _Player) -> PlayerStatus:
        if player.gone:
            return "removed"
        if self.match:
            return self.match.status(player.player_id)
        return "connected" if player.connected else "reconnecting"

    def view(self) -> RoomView:
        return RoomView(
            room_id=self.room_id,
            phase=self.match.phase if self.match else "lobby",
            host=self.players[0].player_id,
            players=[PlayerView(p.player_id, p.nickname, self.status(p)) for p in self.players],
            settings=self.settings,
            expires_at=None if self.started else self.expires_at,
        )


class Rooms:
    """Every live room.

    Call it only from the event loop's thread. No method waits for anything, so each action
    finishes before the next begins and two people can't take the last seat.
    """

    def __init__(
        self,
        config: Config,
        clock: Callable[[], float],
        rng: random.Random,
        sandbox: Sandbox,
        send: Callable[[str, MatchMessage], None],
    ) -> None:
        """`send` passes a match's message to the player with this token."""
        self._config = config
        self._sandbox = sandbox
        self._send = send
        self._rules = config.rooms
        self._limits = config.web
        self._ranges = config.timer_ranges
        self._default_settings = Settings(
            round_1=config.timers.round_1,
            standup_1=config.timers.standup_1,
            round_2=config.timers.round_2,
            standup_2=config.timers.standup_2,
            round_3=config.timers.round_3,
            final_standup=config.timers.final_standup,
            repair=config.timers.repair,
            company="random",
        )
        self._clock = clock
        self._rng = rng
        self._rooms: dict[str, _Room] = {}
        self._room_of: dict[str, _Room] = {}  # Token to room

    def create(self, token: str, nickname: str, ip: str) -> Seat:
        """Make a room, or return the one they're already in."""
        if seat := self.find(token):
            return seat

        nickname = self._clean_nickname(nickname)
        if len(self._rooms) >= self._limits.total_rooms:
            raise GameError(ErrorCode.TOO_FAST, "The server is full. Please try again later.")
        from_this_ip = sum(room.creator_ip == ip for room in self._rooms.values())
        if from_this_ip >= self._limits.active_rooms_per_ip:
            raise GameError(ErrorCode.TOO_FAST, "Too many rooms were made from your network.")

        now = self._clock()
        room = _Room(
            room_id=self._new_room_id(),
            creator_ip=ip,
            settings=self._default_settings,
            expires_at=now + self._rules.lobby_expires_after,
            empty_since=now,
        )
        self._rooms[room.room_id] = room
        log.info("Room created. Rooms open: %d", len(self._rooms))
        return self._add(room, token, nickname)

    def join(self, token: str, room_id: str, nickname: str) -> Seat:
        """Take a seat, or return to the one they already have."""
        room_id = room_id.strip().upper()
        if seat := self.find(token):
            if seat.room.room_id == room_id:
                return seat
            raise GameError(ErrorCode.ALREADY_IN_ROOM, "Leave your current room first.")

        room = self._rooms.get(room_id)
        if room is None:
            raise GameError(ErrorCode.ROOM_NOT_FOUND, "No room has that code. It may have expired.")
        nickname = self._clean_nickname(nickname)
        self._require_lobby(room)
        if len(room.players) >= self._rules.max_players:
            raise GameError(
                ErrorCode.ROOM_FULL, f"This room already has {self._rules.max_players} players."
            )
        if any(p.nickname.casefold() == nickname.casefold() for p in room.players):
            raise GameError(ErrorCode.NAME_TAKEN, "Someone in this room already has that nickname.")
        return self._add(room, token, nickname)

    def leave(self, token: str) -> None:
        """Give up their seat, in the lobby or at the results."""
        room, player = self._require_seat(token)
        if room.finished:
            self._set_connected(token, False)
            self._give_up_seat(player)
            return
        self._require_lobby(room)
        room.players.remove(player)
        del self._room_of[token]
        room.check_if_empty(self._clock())

    def change_settings(self, token: str, settings: Settings) -> Seat:
        room = self._require_host_in_lobby(token)
        if not _within(settings, self._ranges):
            raise GameError(ErrorCode.BAD_INPUT, "A timer is outside its allowed range.")
        room.settings = settings
        return self._seat(token)

    def start(self, token: str) -> Seat:
        room = self._require_host_in_lobby(token)
        if sum(p.connected for p in room.players) < self._rules.min_players:
            raise GameError(
                ErrorCode.BAD_PLAYER_COUNT,
                f"You need at least {self._rules.min_players} connected players.",
            )
        player_of = {p.player_id: p for p in room.players}

        def send(player_id: str, message: MatchMessage) -> None:
            player = player_of[player_id]
            if not player.gone:  # Otherwise they may already be in another room
                self._send(player.token, message)

        room.match = Match(
            self._config,
            self._clock,
            self._sandbox,
            room.settings,
            {p.player_id: p.nickname for p in room.players},
            self._rng.getrandbits(64),
            send,
        )
        for player in room.players:
            room.match.set_connected(player.player_id, player.connected)
        room.expires_at = self._clock() + self._longest_match(room.settings)
        return self._seat(token)

    def act(self, token: str, action: Action) -> None:
        """Do something in the match."""
        room, player = self._require_seat(token)
        if room.match is None:
            raise GameError(ErrorCode.NOT_NOW, "The match hasn't started yet.")
        room.match.handle(player.player_id, action)

    def match_view(self, token: str) -> MatchView | None:
        """Everything this player may see of their match, or nothing in the lobby."""
        room, player = self._require_seat(token)
        return room.match.view(player.player_id) if room.match else None

    def move_time_forward(self) -> None:
        """Let every match act on its timers and finished work. Call this often."""
        for room in self._rooms.values():
            self._move_match_forward(room)

    def connect(self, token: str) -> Seat:
        """Their live connection opened."""
        return self._set_connected(token, True)

    def disconnect(self, token: str) -> None:
        """Their live connection closed. They keep their seat."""
        if self.find(token):
            self._set_connected(token, False)

    def find(self, token: str) -> Seat | None:
        """The seat this token belongs to, if it has one."""
        self._catch_up(token)
        return self._seat(token) if token in self._room_of else None

    def tidy(self) -> None:
        """Delete rooms that are out of time. Every other method does this first."""
        now = self._clock()
        for room in [r for r in self._rooms.values() if self._is_over(r, now)]:
            del self._rooms[room.room_id]
            for player in room.players:
                if not player.gone:
                    del self._room_of[player.token]
            log.info("Room deleted. Rooms open: %d", len(self._rooms))

    def _is_over(self, room: _Room, now: float) -> bool:
        empty_limit = (
            self._rules.abandoned_match_deleted_after
            if room.started
            else self._rules.empty_lobby_deleted_after
        )
        if room.empty_since is not None and now >= room.empty_since + empty_limit:
            return True
        return now >= room.expires_at

    def _longest_match(self, settings: Settings) -> int:
        """A safety limit, in case a match gets stuck."""
        timers = (
            self._config.timers.briefing,
            *(settings.round_1, settings.round_2, settings.round_3),
            *(settings.standup_1, settings.standup_2, settings.final_standup),
            settings.repair,
        )
        return sum(timers) + self._rules.match_overrun_limit

    def _catch_up(self, token: str) -> None:
        """Delete old rooms, and bring this player's match up to date."""
        self.tidy()
        if room := self._room_of.get(token):
            self._move_match_forward(room)

    def _move_match_forward(self, room: _Room) -> None:
        if room.match is None:
            return
        try:
            room.match.move_time_forward()
        except Exception:  # One broken match mustn't stop the others
            log.exception("A match couldn't move on")
        for player in room.players:
            if not player.gone and room.match.status(player.player_id) == "removed":
                self._give_up_seat(player)
        if room.match.phase == "results" and not room.finished:
            room.finished = True
            room.expires_at = self._clock() + self._rules.results_deleted_after

    def _give_up_seat(self, player: _Player) -> None:
        """They're free to join another room, but this one remembers their name."""
        player.gone = True
        del self._room_of[player.token]

    def _add(self, room: _Room, token: str, nickname: str) -> Seat:
        room.add_player(token, nickname)
        self._room_of[token] = room
        if room.empty_since is not None:
            room.empty_since = self._clock()  # Give them time to open their connection
        return self._seat(token)

    def _set_connected(self, token: str, connected: bool) -> Seat:
        room, player = self._require_seat(token)
        player.connected = connected
        if room.match:
            room.match.set_connected(player.player_id, connected)
        room.check_if_empty(self._clock())
        return self._seat(token)

    def _seat(self, token: str) -> Seat:
        room, player = self._require_seat(token)
        return Seat(player.player_id, room.view())

    def _require_seat(self, token: str) -> tuple[_Room, _Player]:
        self._catch_up(token)
        room = self._room_of.get(token)
        if room is None:
            raise GameError(ErrorCode.NOT_IN_ROOM, "You're not in a room.")
        return room, next(p for p in room.players if p.token == token)

    def _require_lobby(self, room: _Room) -> None:
        if room.started:
            raise GameError(ErrorCode.MATCH_STARTED, "The match has already started.")

    def _require_host_in_lobby(self, token: str) -> _Room:
        room, player = self._require_seat(token)
        if player is not room.players[0]:
            raise GameError(ErrorCode.NOT_HOST, "Only the host can do that.")
        self._require_lobby(room)
        return room

    def _new_room_id(self) -> str:
        while True:
            letters = self._rng.choices(self._rules.code_alphabet, k=self._rules.code_length)
            if (room_id := "".join(letters)) not in self._rooms:
                return room_id

    def _clean_nickname(self, nickname: str) -> str:
        """Tidy a nickname so that two which look the same count as the same."""
        cleaned = " ".join(unicodedata.normalize("NFKC", nickname).split())
        longest = self._limits.nickname_length
        if not cleaned or len(cleaned) > longest or not cleaned.isprintable():
            raise GameError(ErrorCode.BAD_INPUT, f"Pick a nickname of 1 to {longest} characters.")
        return cleaned


def _within(settings: Settings, ranges: TimerRanges) -> bool:
    rounds = (settings.round_1, settings.round_2, settings.round_3)
    standups = (settings.standup_1, settings.standup_2, settings.final_standup)
    return (
        all(ranges.round.contains(t) for t in rounds)
        and all(ranges.standup.contains(t) for t in standups)
        and ranges.repair.contains(settings.repair)
    )
