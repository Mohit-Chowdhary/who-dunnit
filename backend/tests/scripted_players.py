"""Plays through the real server, using only what a browser could use.

`running_server` starts uvicorn on a free port. Each `ScriptedPlayer` is one browser: it keeps
its own cookie, calls endpoints and holds one WebSocket. Everything it's sent is kept in
`heard`, so tests can check what was and wasn't revealed.
"""

import contextlib
import json
import threading
import time
from collections.abc import Callable, Iterator
from http.cookies import SimpleCookie
from typing import Any

import httpx2
import uvicorn
from app.config import Config
from app.web import create_app, server_options
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import ClientConnection, connect
from websockets.typing import Origin

PATIENCE = 5  # Seconds to wait for something that should happen straight away

Message = dict[str, Any]


class FakeClock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@contextlib.contextmanager
def running_server(
    config: Config | None = None, clock: Callable[[], float] = time.time
) -> Iterator[str]:
    """Run the real server and give back its address, such as 127.0.0.1:51234."""
    config = config or Config()
    server = uvicorn.Server(
        uvicorn.Config(create_app(config, clock), port=0, log_config=None, **server_options(config))
    )
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        wait_until(lambda: server.started)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join()


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + PATIENCE
    while not condition():
        assert time.monotonic() < deadline, "It never happened"
        time.sleep(0.01)


class ScriptedPlayer:
    def __init__(self, address: str, nickname: str = "", token: str | None = None) -> None:
        self.address = address
        self.nickname = nickname
        self.token = token
        self.set_cookie = ""  # The last Set-Cookie header, for checking its settings
        self.heard: list[str] = []
        self.socket: ClientConnection | None = None

    # Endpoints

    def post(
        self, path: str, body: object = None, origin: str | None = "own site"
    ) -> httpx2.Response:
        headers = self._headers()
        if origin is not None:
            headers["Origin"] = f"http://{self.address}" if origin == "own site" else origin
        return self._request("POST", path, headers, body)

    def get(self, path: str) -> httpx2.Response:
        return self._request("GET", path, self._headers())

    def create(self) -> httpx2.Response:
        return self.post("/create", {"nickname": self.nickname})

    def join(self, room_id: str) -> httpx2.Response:
        return self.post("/join", {"room_id": room_id, "nickname": self.nickname})

    def seat(self) -> Message | None:
        seat: Message | None = self.get("/me").json()["seat"]
        return seat

    # WebSocket

    def connect(self) -> Message:
        """Open the live connection, like loading the page. Returns the first message."""
        self.open_socket()
        return self.next_message()

    def open_socket(self, origin: str | None = None) -> None:
        self.socket = connect(
            f"ws://{self.address}/ws",
            origin=Origin(origin or f"http://{self.address}"),
            additional_headers=self._headers(),
            open_timeout=PATIENCE,
            legacy=True,  # Returns the connection itself, so it can stay open between steps
        )

    def disconnect(self) -> None:
        if self.socket:
            self.socket.close()

    def next_message(self) -> Message:
        assert self.socket
        text = self.socket.recv(timeout=PATIENCE)
        assert isinstance(text, str)
        self.heard.append(text)
        message: Message = json.loads(text)
        return message

    def wait_for_room(self, condition: Callable[[Message], bool]) -> Message:
        """Listen until an update shows the room in some state."""
        while True:
            message = self.next_message()
            if message["type"] == "room_updated" and condition(message["room"]):
                room: Message = message["room"]
                return room

    def wait_for_close(self) -> int:
        """Listen until the server closes the connection. Returns the reason's code."""
        try:
            while True:
                self.next_message()
        except ConnectionClosed as closed:
            assert closed.rcvd
            return closed.rcvd.code

    def _headers(self) -> dict[str, str]:
        return {"Cookie": f"session={self.token}"} if self.token else {}

    def _request(
        self, method: str, path: str, headers: dict[str, str], body: object = None
    ) -> httpx2.Response:
        response = httpx2.request(
            method, f"http://{self.address}{path}", headers=headers, json=body, timeout=PATIENCE
        )
        self.heard.append(response.text)
        if header := response.headers.get("set-cookie"):
            self.set_cookie = header
            self.token = SimpleCookie(header)["session"].value
        return response


def fill_room(address: str, players: int) -> list[ScriptedPlayer]:
    """A lobby where everyone is connected. The first player is the host."""
    group = [ScriptedPlayer(address, f"Player {n}") for n in range(1, players + 1)]
    room_id = group[0].create().json()["room_id"]
    for player in group[1:]:
        assert player.join(room_id).status_code == 200
    for player in group:
        player.connect()
    return group
