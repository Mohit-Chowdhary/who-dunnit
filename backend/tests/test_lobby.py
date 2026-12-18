"""Scripted players using the lobby through the real server."""

import logging
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import httpx2
import pytest
from app.config import Config
from app.errors import ErrorCode
from tests.scripted_players import FakeClock, Message, ScriptedPlayer, fill_room, running_server
from websockets.exceptions import InvalidStatus


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def address(clock: FakeClock) -> Iterator[str]:
    config = Config()
    quick_tidying = replace(config, web=replace(config.web, tidy_every=0.02))
    with running_server(quick_tidying, clock) as address:
        yield address


def names(room: Message) -> list[str]:
    return [player["nickname"] for player in room["players"]]


def new_settings(room: Message) -> Message:
    return {**room["settings"], "round_1": 300, "company": "geronimos"}


# The whole lobby


def test_players_create_join_change_settings_leave_and_start(address: str) -> None:
    host, bob, cat, dan, eve = fill_room(address, 5)

    room = host.wait_for_room(lambda room: len(room["players"]) == 5)
    assert room["host"] == "p1"
    assert room["phase"] == "lobby"

    changed = host.post("/settings", new_settings(room))
    assert changed.json() == new_settings(room)
    for player in (host, bob, cat, dan, eve):
        player.wait_for_room(lambda room: room["settings"]["round_1"] == 300)

    assert eve.post("/leave").json() == {"success": True}
    assert eve.wait_for_close() == 4002
    assert eve.seat() is None
    host.wait_for_room(lambda room: len(room["players"]) == 4)

    assert host.post("/start").json() == {"success": True}
    for player in (host, bob, cat, dan):
        room = player.wait_for_room(lambda room: room["phase"] == "briefing")
        assert room["expires_at"] is None
        assert room["settings"]["company"] == "geronimos"


def test_ten_players_joining_at_once_fill_only_the_empty_seats(address: str) -> None:
    room_id = ScriptedPlayer(address, "Host").create().json()["room_id"]
    joiners = [ScriptedPlayer(address, f"Joiner {n}") for n in range(10)]

    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(lambda player: player.join(room_id), joiners))

    assert sorted(r.status_code for r in results) == [200] * 5 + [409] * 5
    assert {r.json()["error"] for r in results if r.status_code == 409} == {"ROOM_FULL"}
    seated = [player for player in joiners if player.seat()]
    assert len(seated) == 5
    seat = seated[0].seat()
    assert seat
    assert len(seat["room"]["players"]) == 6


def test_double_clicking_start_works_once(address: str) -> None:
    host = fill_room(address, 4)[0]

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: host.post("/start"), range(2)))

    assert sorted(r.status_code for r in results) == [200, 409]


# Staying in one room


def test_creating_again_returns_the_same_room(address: str) -> None:
    ann = ScriptedPlayer(address, "Ann")
    first = ann.create()

    assert first.status_code == 200
    assert ann.create().json() == first.json()


def test_joining_again_returns_the_same_seat(address: str, clock: FakeClock) -> None:
    ann, bob = ScriptedPlayer(address, "Ann"), ScriptedPlayer(address, "Bob")
    room_id = ann.create().json()["room_id"]
    first = bob.join(room_id).json()
    clock.advance(2)

    assert bob.join(room_id).json() == first


def test_next_player_becomes_host_when_the_host_leaves(address: str) -> None:
    host, bob, cat = fill_room(address, 3)

    host.post("/leave")

    room = cat.wait_for_room(lambda room: len(room["players"]) == 2)
    assert names(room) == ["Player 2", "Player 3"]
    assert room["host"] == "p2"
    assert bob.post("/settings", new_settings(room)).status_code == 200
    assert cat.post("/settings", new_settings(room)).json()["error"] == "NOT_HOST"


# Reconnecting


def test_reconnecting_restores_the_same_player(address: str) -> None:
    host, bob = fill_room(address, 2)

    bob.disconnect()
    host.wait_for_room(lambda room: room["players"][1]["status"] == "reconnecting")

    # A new browser tab has nothing but the cookie
    again = ScriptedPlayer(address, token=bob.token)
    sync = again.connect()
    assert sync["type"] == "state_sync"
    assert sync["player_id"] == "p2"
    assert names(sync["room"]) == ["Player 1", "Player 2"]
    host.wait_for_room(lambda room: room["players"][1]["status"] == "connected")


def test_second_tab_replaces_the_first(address: str) -> None:
    host, bob = fill_room(address, 2)
    second_tab = ScriptedPlayer(address, token=bob.token)

    assert second_tab.connect()["player_id"] == "p2"
    assert bob.wait_for_close() == 4001

    # The first tab closing must not make the player look disconnected
    host.post("/settings", new_settings(second_tab.seat()["room"]))  # type: ignore[index]
    room = second_tab.wait_for_room(lambda room: room["settings"]["round_1"] == 300)
    assert room["players"][1]["status"] == "connected"


def test_connecting_without_a_room_says_so(address: str) -> None:
    stranger = ScriptedPlayer(address)

    assert stranger.connect()["error"] == "NOT_IN_ROOM"
    assert stranger.wait_for_close() == 4002


def test_state_sync_has_everything_the_lobby_needs(address: str, clock: FakeClock) -> None:
    ann = ScriptedPlayer(address, "Ann")
    ann.create()
    sync = ann.connect()

    assert sync["server_time"] == clock.now
    assert sync["room"]["expires_at"] == clock.now + 600
    assert sync["timer_ranges"]["round"].keys() == {"low", "high"}
    assert sync["min_players"] == 4


def test_unknown_messages_are_refused_without_closing(address: str) -> None:
    ann = fill_room(address, 1)[0]
    assert ann.next_message()["type"] == "room_updated"
    assert ann.socket

    for message in ('{"type": "nonsense"}', "not json", b"bytes"):
        ann.socket.send(message)
        assert ann.next_message()["error"] == "BAD_INPUT"


def test_huge_messages_close_the_connection(address: str) -> None:
    ann = fill_room(address, 1)[0]
    assert ann.socket

    ann.socket.send("x" * (32 * 1024 + 1))

    assert ann.wait_for_close() == 1009


# Deleting rooms


def test_players_are_told_when_their_lobby_expires(address: str, clock: FakeClock) -> None:
    group = fill_room(address, 2)

    clock.advance(600)

    assert [player.wait_for_close() for player in group] == [4002, 4002]
    assert group[0].seat() is None


# Errors. Each function ends with the response that should have the error


def room_not_found(address: str, _: FakeClock) -> httpx2.Response:
    return ScriptedPlayer(address, "Ann").join("NOROOM")


def room_full(address: str, _: FakeClock) -> httpx2.Response:
    host = fill_room(address, 6)[0]
    return ScriptedPlayer(address, "Seventh").join(host.seat()["room"]["room_id"])  # type: ignore[index]


def name_taken(address: str, _: FakeClock) -> httpx2.Response:
    room_id = ScriptedPlayer(address, "Ann").create().json()["room_id"]
    return ScriptedPlayer(address, "ann").join(room_id)


def already_in_room(address: str, _: FakeClock) -> httpx2.Response:
    ann, bob = ScriptedPlayer(address, "Ann"), ScriptedPlayer(address, "Bob")
    ann.create()
    return ann.join(bob.create().json()["room_id"])


def not_in_room(address: str, _: FakeClock) -> httpx2.Response:
    return ScriptedPlayer(address, "Ann").post("/start")


def match_started(address: str, _: FakeClock) -> httpx2.Response:
    host = fill_room(address, 4)[0]
    host.post("/start")
    return host.post("/start")


def not_host(address: str, _: FakeClock) -> httpx2.Response:
    return fill_room(address, 4)[1].post("/start")


def bad_player_count(address: str, _: FakeClock) -> httpx2.Response:
    return fill_room(address, 3)[0].post("/start")


def too_fast(address: str, _: FakeClock) -> httpx2.Response:
    ann = ScriptedPlayer(address, "Ann")
    ann.join("NOROOM")
    return ann.join("NOROOM")


def bad_input(address: str, _: FakeClock) -> httpx2.Response:
    return ScriptedPlayer(address).post("/create", {})


def wrong_site(address: str, _: FakeClock) -> httpx2.Response:
    return ScriptedPlayer(address, "Ann").post(
        "/create", {"nickname": "Ann"}, origin="https://evil.example"
    )


ERRORS: dict[ErrorCode, tuple[int, Callable[[str, FakeClock], httpx2.Response]]] = {
    ErrorCode.ROOM_NOT_FOUND: (404, room_not_found),
    ErrorCode.ROOM_FULL: (409, room_full),
    ErrorCode.NAME_TAKEN: (409, name_taken),
    ErrorCode.ALREADY_IN_ROOM: (409, already_in_room),
    ErrorCode.NOT_IN_ROOM: (409, not_in_room),
    ErrorCode.MATCH_STARTED: (409, match_started),
    ErrorCode.NOT_HOST: (403, not_host),
    ErrorCode.BAD_PLAYER_COUNT: (409, bad_player_count),
    ErrorCode.TOO_FAST: (429, too_fast),
    ErrorCode.BAD_INPUT: (422, bad_input),
    ErrorCode.WRONG_SITE: (403, wrong_site),
}


def test_every_error_code_is_covered() -> None:
    # See test_round_1.py and test_sabotage.py
    only_during_matches = {ErrorCode.NOT_NOW, ErrorCode.CODE_TOO_LONG, ErrorCode.LINE_CHANGED}
    assert ERRORS.keys() | only_during_matches == set(ErrorCode)


@pytest.mark.parametrize("code", ERRORS)
def test_error(address: str, clock: FakeClock, code: ErrorCode) -> None:
    status, cause = ERRORS[code]
    response = cause(address, clock)

    assert response.json()["error"] == code
    assert response.json()["message"]
    assert response.json().keys() == {"error", "message"}
    assert response.status_code == status


def test_everything_about_a_lobby_locks_when_the_match_starts(address: str) -> None:
    host, bob, *_ = fill_room(address, 4)
    host.post("/start")
    seat = host.seat()
    assert seat

    late = ScriptedPlayer(address, "Late").join(seat["room"]["room_id"])
    settings = host.post("/settings", new_settings(seat["room"]))
    leaving = bob.post("/leave")

    assert [r.json()["error"] for r in (late, settings, leaving)] == ["MATCH_STARTED"] * 3


@pytest.mark.parametrize(
    "change", [{"round_1": 1}, {"company": "acme"}, {"repair": None}, {"round_2": "soon"}]
)
def test_bad_settings_are_refused(address: str, change: Message) -> None:
    ann = ScriptedPlayer(address, "Ann")
    ann.create()
    seat = ann.seat()
    assert seat

    response = ann.post("/settings", seat["room"]["settings"] | change)

    assert (response.status_code, response.json()["error"]) == (422, "BAD_INPUT")
    assert ann.seat() == seat


# Limits


def test_joining_is_allowed_again_after_2_seconds(address: str, clock: FakeClock) -> None:
    room_id = ScriptedPlayer(address, "Ann").create().json()["room_id"]
    bob = ScriptedPlayer(address, "Bob")
    assert bob.join("NOROOM").json()["error"] == "ROOM_NOT_FOUND"

    clock.advance(1.9)
    assert bob.join(room_id).json()["error"] == "TOO_FAST"
    clock.advance(0.1)
    assert bob.join(room_id).status_code == 200


def test_ten_wrong_codes_block_the_network_for_a_minute(address: str, clock: FakeClock) -> None:
    ann = ScriptedPlayer(address, "Ann")
    room_id = ann.create().json()["room_id"]
    ann.connect()
    for _ in range(10):
        assert ScriptedPlayer(address, "Guesser").join("NOROOM").status_code == 404

    # Even a right code is refused, or guessing could carry on
    assert ScriptedPlayer(address, "Bob").join(room_id).json()["error"] == "TOO_FAST"
    clock.advance(60)
    assert ScriptedPlayer(address, "Bob").join(room_id).status_code == 200


# Web safety


@pytest.mark.parametrize("origin", ["https://evil.example", "null", None])
def test_posts_from_other_sites_are_refused(address: str, origin: str | None) -> None:
    host = fill_room(address, 1)[0]

    assert host.post("/leave", origin=origin).json()["error"] == "WRONG_SITE"
    assert host.seat()


def test_websockets_from_other_sites_are_refused(address: str) -> None:
    host = fill_room(address, 1)[0]
    stolen = ScriptedPlayer(address, token=host.token)

    with pytest.raises(InvalidStatus) as refused:
        stolen.open_socket(origin="https://evil.example")
    assert refused.value.response.status_code == 403


def test_cookie_is_protected_and_set_once(address: str) -> None:
    ann = ScriptedPlayer(address, "Ann")
    ann.join("NOROOM")
    settings = {part.strip().lower() for part in ann.set_cookie.split(";")}
    assert {"httponly", "secure", "samesite=lax"} <= settings

    token = ann.token
    ann.create()
    assert ann.token == token


def test_made_up_tokens_are_replaced(address: str) -> None:
    ann = ScriptedPlayer(address, "Ann", token="guessable")
    ann.create()

    assert ann.token != "guessable"


def test_tokens_never_appear_in_messages_or_logs(
    address: str, clock: FakeClock, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    group = fill_room(address, 5)
    group[4].post("/leave")
    group[4].join("NOROOM")
    group[1].post("/start")
    group[1].post("/settings", {"company": 1})
    group[0].post("/start")
    group[3].disconnect()
    ScriptedPlayer(address, token=group[3].token).connect()
    clock.advance(1)
    for player in group[:3]:
        player.wait_for_room(lambda room: room["phase"] == "briefing")
        player.get("/me")

    everything = caplog.text + "".join(text for player in group for text in player.heard)
    assert "Room created" in caplog.text
    assert "POST /start" in caplog.text
    for player in group:
        assert player.token
        assert player.token not in everything
