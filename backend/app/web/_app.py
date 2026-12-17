import asyncio
import contextlib
import logging
import random
import re
import secrets
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from fastapi import FastAPI, Request, Response, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.requests import HTTPConnection

from app.config import Config
from app.errors import ErrorCode, GameError
from app.match import MatchMessage, Settings
from app.rooms import Rooms, Seat
from app.sandbox import Sandbox
from app.web._connections import CloseCode, Connection
from app.web._limits import RateLimit
from app.web._messages import (
    CreateRequest,
    CreateResponse,
    ErrorMessage,
    ErrorResponse,
    JoinRequest,
    MeResponse,
    PlayerMessage,
    RoomUpdated,
    StateSync,
    Success,
)
from app.web._own_site import OwnSiteOnly

log = logging.getLogger(__name__)

COOKIE = "session"
TOKEN_BYTES = 32
TOKEN_SHAPE = re.compile(r"[A-Za-z0-9_-]{43}")  # What TOKEN_BYTES looks like as text

STATUS = {
    ErrorCode.ROOM_NOT_FOUND: 404,
    ErrorCode.NOT_HOST: 403,
    ErrorCode.WRONG_SITE: 403,
    ErrorCode.TOO_FAST: 429,
    ErrorCode.BAD_INPUT: 422,
}
OTHER_STATUS = 409
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    status: {"model": ErrorResponse} for status in sorted({*STATUS.values(), OTHER_STATUS})
}


def create_app(
    config: Config | None = None,
    clock: Callable[[], float] = time.time,
    rng: random.Random | None = None,
    sandbox: Sandbox | None = None,
) -> FastAPI:
    """Build the server. Tests pass in their own clock and randomness."""
    config = config or Config()
    sandbox = sandbox or Sandbox(config.sandbox)
    connections: dict[str, Connection] = {}  # Token to connection

    def tell(token: str, message: MatchMessage) -> None:
        if connection := connections.get(token):  # Otherwise they catch up when they reconnect
            connection.send(message)

    rooms = Rooms(config, clock, rng or secrets.SystemRandom(), sandbox, tell)
    join_cooldown = RateLimit(1, config.web.join_cooldown, clock)
    wrong_codes = RateLimit(config.web.wrong_codes_per_minute, 60, clock)

    def publish(room_id: str | None = None) -> None:
        """Send a room to everyone in it, and close connections that no longer have a room."""
        for token, connection in list(connections.items()):
            seat = rooms.find(token)
            if seat is None:
                del connections[token]
                connection.close(CloseCode.NOT_IN_ROOM)
            elif seat.room.room_id == room_id:
                connection.send(RoomUpdated(room=seat.room))

    def sync(token: str) -> StateSync:
        """Everything this player may see."""
        match = rooms.match_view(token)  # First, because it can change the phase
        seat = rooms.connect(token)
        return StateSync(
            server_time=clock(),
            player_id=seat.player_id,
            room=seat.room,
            timer_ranges=config.timer_ranges,
            min_players=config.rooms.min_players,
            match=match,
        )

    def tidy() -> None:
        rooms.tidy()
        publish()
        join_cooldown.forget_old()
        wrong_codes.forget_old()

    async def repeat(job: Callable[[], None], every: float) -> None:
        while True:
            await asyncio.sleep(every)
            try:
                job()
            except Exception:
                log.exception("A repeating job failed")

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        jobs = [
            asyncio.create_task(repeat(rooms.move_time_forward, config.web.tick_every)),
            asyncio.create_task(repeat(tidy, config.web.tidy_every)),
        ]
        yield
        for job in jobs:
            job.cancel()
        sandbox.close()

    app = FastAPI(title="Who Dunnit", lifespan=lifespan)

    @app.middleware("http")
    async def remember_new_session(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        if token := getattr(request.state, "new_token", None):
            response.set_cookie(COOKIE, token, httponly=True, secure=True, samesite="lax")
        return response

    app.add_middleware(OwnSiteOnly)

    @app.exception_handler(GameError)
    async def refused(_: Request, error: GameError) -> JSONResponse:
        body = ErrorResponse(error=error.code, message=error.message)
        return JSONResponse(body.model_dump(), STATUS.get(error.code, OTHER_STATUS))

    @app.exception_handler(RequestValidationError)
    async def bad_input(request: Request, _: RequestValidationError) -> JSONResponse:
        return await refused(
            request, GameError(ErrorCode.BAD_INPUT, "Some information was missing or invalid.")
        )

    # Every endpoint must be `async def`. FastAPI runs plain `def` ones in other threads, and
    # Rooms relies on actions happening one at a time.

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/create", responses=ERROR_RESPONSES)
    async def create(body: CreateRequest, request: Request) -> CreateResponse:
        room = rooms.create(_token_or_new(request), body.nickname, _ip(request)).room
        return CreateResponse(room_id=room.room_id, expires_at=room.expires_at)

    @app.post("/join", responses=ERROR_RESPONSES)
    async def join(body: JoinRequest, request: Request) -> Seat:
        token, ip = _token_or_new(request), _ip(request)
        if join_cooldown.reached(token):
            raise GameError(ErrorCode.TOO_FAST, "Wait a moment before trying again.")
        join_cooldown.record(token)
        if wrong_codes.reached(ip):
            raise GameError(ErrorCode.TOO_FAST, "Too many wrong codes. Try again in a minute.")
        try:
            seat = rooms.join(token, body.room_id, body.nickname)
        except GameError as error:
            if error.code == ErrorCode.ROOM_NOT_FOUND:
                wrong_codes.record(ip)
            raise
        publish(seat.room.room_id)
        return seat

    @app.post("/leave", responses=ERROR_RESPONSES)
    async def leave(request: Request) -> Success:
        token = _token(request)
        seat = rooms.find(token)
        rooms.leave(token)
        publish(seat.room.room_id if seat else None)
        return Success()

    @app.post("/settings", responses=ERROR_RESPONSES)
    async def settings(body: Settings, request: Request) -> Settings:
        room = rooms.change_settings(_token(request), body).room
        publish(room.room_id)
        return room.settings

    @app.post("/start", responses=ERROR_RESPONSES)
    async def start(request: Request) -> Success:
        publish(rooms.start(_token(request)).room.room_id)
        return Success()

    @app.get("/me")
    async def me(request: Request) -> MeResponse:
        return MeResponse(seat=rooms.find(_token(request)))

    @app.websocket("/ws")
    async def live(socket: WebSocket) -> None:
        await socket.accept()
        token = _token(socket)
        connection = Connection(socket, config.web.websocket_outbox)

        def on_message(text: str | None) -> None:
            try:
                rooms.act(token, PlayerMessage.validate_json(text or ""))
            except ValidationError:
                connection.send(
                    ErrorMessage(error=ErrorCode.BAD_INPUT, message="That message isn't valid.")
                )
            except GameError as error:
                connection.send(ErrorMessage(error=error.code, message=error.message))
            else:
                # The last edits from before a refresh can arrive after the new page has connected
                if (current := connections.get(token)) and current is not connection:
                    current.send(sync(token))

        try:
            welcome = sync(token)
        except GameError as error:
            connection.send(ErrorMessage(error=error.code, message=error.message))
            connection.close(CloseCode.NOT_IN_ROOM)
            await connection.run(on_message)
            return

        if old := connections.pop(token, None):
            old.close_after(CloseCode.REPLACED, config.web.old_tab_grace)
        connection.send(welcome)
        connections[token] = connection
        publish(welcome.room.room_id)
        try:
            await connection.run(on_message)
        finally:
            if connections.get(token) is connection:
                del connections[token]
                rooms.disconnect(token)
                publish(welcome.room.room_id)

    return app


def _token(connection: HTTPConnection) -> str:
    """Their session token, or an empty string, which never has a seat."""
    token = connection.cookies.get(COOKIE, "")
    return token if TOKEN_SHAPE.fullmatch(token) else ""


def _token_or_new(request: Request) -> str:
    """Their session token. If they have none, makes one and sets the cookie."""
    if token := _token(request):
        return token
    new_token = secrets.token_urlsafe(TOKEN_BYTES)
    request.state.new_token = new_token
    return new_token


def _ip(request: Request) -> str:
    return request.client.host if request.client else ""
