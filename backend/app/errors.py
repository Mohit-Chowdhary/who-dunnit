"""Every error a player can be sent. Listed in docs/03-api-and-events.md."""

from enum import StrEnum


class ErrorCode(StrEnum):
    ROOM_NOT_FOUND = "ROOM_NOT_FOUND"
    ROOM_FULL = "ROOM_FULL"
    NAME_TAKEN = "NAME_TAKEN"
    ALREADY_IN_ROOM = "ALREADY_IN_ROOM"
    NOT_IN_ROOM = "NOT_IN_ROOM"
    MATCH_STARTED = "MATCH_STARTED"
    NOT_HOST = "NOT_HOST"
    BAD_PLAYER_COUNT = "BAD_PLAYER_COUNT"
    TOO_FAST = "TOO_FAST"
    BAD_INPUT = "BAD_INPUT"
    WRONG_SITE = "WRONG_SITE"
    NOT_NOW = "NOT_NOW"
    CODE_TOO_LONG = "CODE_TOO_LONG"
    LINE_CHANGED = "LINE_CHANGED"


class GameError(Exception):
    """An action was refused. The message is shown to the player, so keep secrets out of it."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
