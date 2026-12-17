"""Lobby rules that depend on time or are awkward to reach through the real server."""

import random
from concurrent.futures import Future
from dataclasses import replace

import pytest
from app.config import Config
from app.errors import ErrorCode, GameError
from app.match import Settings
from app.rooms import Rooms
from app.sandbox import Sandbox
from tests.scripted_players import FakeClock

IP = "1.2.3.4"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def rooms(clock: FakeClock) -> Rooms:
    config = Config()
    return Rooms(config, clock, random.Random(1), Sandbox(config.sandbox), lambda *_: None)


def started_room(rooms: Rooms) -> list[str]:
    tokens = ["a", "b", "c", "d"]
    room_id = rooms.create("a", "a", IP).room.room_id
    for token in tokens:
        rooms.join(token, room_id, token)
        rooms.connect(token)
    rooms.start("a")
    return tokens


# Deleting rooms


def test_lobby_is_deleted_after_10_minutes_even_if_people_are_connected(
    rooms: Rooms, clock: FakeClock
) -> None:
    seat = rooms.create("a", "Ann", IP)
    rooms.connect("a")
    assert seat.room.expires_at == clock.now + 600

    clock.advance(599)
    assert rooms.find("a")
    clock.advance(1)
    assert rooms.find("a") is None
    with pytest.raises(GameError, match=ErrorCode.ROOM_NOT_FOUND):
        rooms.join("b", seat.room.room_id, "Bob")


def test_lobby_is_deleted_after_nobody_is_connected_for_60_seconds(
    rooms: Rooms, clock: FakeClock
) -> None:
    rooms.create("a", "Ann", IP)
    rooms.connect("a")
    clock.advance(100)
    rooms.disconnect("a")

    clock.advance(59)
    assert rooms.find("a")
    clock.advance(1)
    assert rooms.find("a") is None


def test_reconnecting_restarts_the_60_seconds(rooms: Rooms, clock: FakeClock) -> None:
    rooms.create("a", "Ann", IP)
    clock.advance(59)
    rooms.connect("a")
    rooms.disconnect("a")
    clock.advance(59)

    assert rooms.find("a")


def test_one_connected_player_keeps_the_lobby(rooms: Rooms, clock: FakeClock) -> None:
    room_id = rooms.create("a", "Ann", IP).room.room_id
    rooms.join("b", room_id, "Bob")
    rooms.connect("a")
    rooms.connect("b")
    rooms.disconnect("a")
    clock.advance(300)

    assert rooms.find("a")


def test_lobby_everyone_left_is_deleted_after_60_seconds(rooms: Rooms, clock: FakeClock) -> None:
    room_id = rooms.create("a", "Ann", IP).room.room_id
    rooms.connect("a")
    rooms.leave("a")

    clock.advance(59)
    seat = rooms.join("b", room_id, "Bob")
    assert seat.room.host == seat.player_id
    rooms.leave("b")
    clock.advance(60)
    with pytest.raises(GameError, match=ErrorCode.ROOM_NOT_FOUND):
        rooms.join("c", room_id, "Cat")


def test_started_room_outlives_the_lobby_limit(rooms: Rooms, clock: FakeClock) -> None:
    tokens = started_room(rooms)
    clock.advance(601)
    seat = rooms.find("a")
    assert seat
    assert seat.room.expires_at is None

    for token in tokens:
        rooms.disconnect(token)
    clock.advance(119)
    assert rooms.find("a")
    clock.advance(1)
    assert rooms.find("a") is None


def test_stuck_match_is_deleted_15_minutes_after_its_timers_should_have_ended(
    rooms: Rooms, clock: FakeClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    stuck: Future[None] = Future()
    monkeypatch.setattr("app.match._match.create_match", lambda *_: stuck.result())
    started_room(rooms)
    clock.advance(20 + 3 * 240 + 90 + 150 + 90 + 180 + 15 * 60 - 1)
    assert rooms.find("a")
    clock.advance(1)
    assert rooms.find("a") is None
    stuck.set_result(None)


# Limits on rooms


def test_one_network_can_have_10_rooms_until_one_is_deleted(rooms: Rooms, clock: FakeClock) -> None:
    for n in range(10):
        rooms.create(f"t{n}", "Ann", IP)
        rooms.connect(f"t{n}")
    with pytest.raises(GameError, match=ErrorCode.TOO_FAST):
        rooms.create("extra", "Ann", IP)
    rooms.create("elsewhere", "Ann", "5.6.7.8")

    rooms.disconnect("t0")
    clock.advance(60)
    rooms.create("extra", "Ann", IP)


def test_server_has_at_most_50_rooms(rooms: Rooms) -> None:
    for n in range(50):
        rooms.create(f"t{n}", "Ann", ip=str(n))
    with pytest.raises(GameError, match=ErrorCode.TOO_FAST):
        rooms.create("extra", "Ann", "new")


# Nicknames and codes


@pytest.mark.parametrize("nickname", ["", "   ", "x" * 13, "a\x00b", "a\u200bb", "\u202eAnn"])
def test_bad_nicknames_are_refused(rooms: Rooms, nickname: str) -> None:
    with pytest.raises(GameError, match=ErrorCode.BAD_INPUT):
        rooms.create("a", nickname, IP)


def test_nicknames_are_tidied(rooms: Rooms) -> None:
    seat = rooms.create("a", "  Ann   Lee ", IP)

    assert seat.room.players[0].nickname == "Ann Lee"


@pytest.mark.parametrize("nickname", ["Ann Lee", "ann lee", " Ann  Lee", "\uff21nn Lee"])
def test_nicknames_that_look_the_same_are_taken(rooms: Rooms, nickname: str) -> None:
    room_id = rooms.create("a", "Ann Lee", IP).room.room_id

    with pytest.raises(GameError, match=ErrorCode.NAME_TAKEN):
        rooms.join("b", room_id, nickname)


def test_room_codes_can_be_typed_in_lower_case(rooms: Rooms) -> None:
    room_id = rooms.create("a", "Ann", IP).room.room_id

    assert rooms.join("b", f" {room_id.lower()} ", "Bob").room.room_id == room_id


# Settings and starting


@pytest.mark.parametrize(
    "timer",
    ["round_1", "round_2", "round_3", "standup_1", "standup_2", "final_standup", "repair"],
)
def test_every_timer_is_checked_against_its_range(rooms: Rooms, timer: str) -> None:
    defaults: Settings = rooms.create("a", "Ann", IP).room.settings
    ranges = Config().timer_ranges
    allowed = {"round": ranges.round, "repair": ranges.repair}.get(
        timer.split("_")[0], ranges.standup
    )

    for value in (allowed.low, allowed.high):
        changed = replace(defaults, **{timer: value})  # type: ignore[arg-type]
        assert rooms.change_settings("a", changed).room.settings == changed
    for value in (allowed.low - 1, allowed.high + 1):
        with pytest.raises(GameError, match=ErrorCode.BAD_INPUT):
            rooms.change_settings("a", replace(defaults, **{timer: value}))  # type: ignore[arg-type]


def test_disconnected_players_dont_count_towards_starting(rooms: Rooms) -> None:
    room_id = rooms.create("a", "a", IP).room.room_id
    for token in "bcde":
        rooms.join(token, room_id, token)
    for token in "abc":
        rooms.connect(token)
    with pytest.raises(GameError, match=ErrorCode.BAD_PLAYER_COUNT):
        rooms.start("a")

    rooms.connect("d")
    assert rooms.start("a").room.phase == "briefing"


def test_player_ids_are_never_reused(rooms: Rooms) -> None:
    room_id = rooms.create("a", "Ann", IP).room.room_id
    first = rooms.join("b", room_id, "Bob").player_id
    rooms.leave("b")

    assert rooms.join("c", room_id, "Cat").player_id != first
