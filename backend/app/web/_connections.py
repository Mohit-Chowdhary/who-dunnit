import asyncio
import contextlib
from collections.abc import Callable
from enum import IntEnum

from fastapi import WebSocket

from app.web._messages import ServerMessage


class CloseCode(IntEnum):
    """Why the server closed a connection. See docs/03-api-and-events.md."""

    REPLACED = 4001
    NOT_IN_ROOM = 4002
    TOO_SLOW = 1013


class Connection:
    """One player's WebSocket.

    Sending never waits. Messages join a queue, so they arrive in order and one slow browser
    can't hold up the room.
    """

    def __init__(self, socket: WebSocket, outbox_size: int) -> None:
        self._socket = socket
        self._outbox_size = outbox_size
        self._outbox: asyncio.Queue[str | CloseCode] = asyncio.Queue()
        self._closing = False

    def send(self, message: ServerMessage) -> None:
        if self._closing:
            return
        if self._outbox.qsize() >= self._outbox_size:
            self.close(CloseCode.TOO_SLOW)
        else:
            self._outbox.put_nowait(message.model_dump_json())

    def close(self, code: CloseCode) -> None:
        """Close once everything already sent has gone out."""
        if not self._closing:
            self._closing = True
            self._outbox.put_nowait(code)

    def close_after(self, code: CloseCode, seconds: float) -> None:
        """Close soon, but still listen until then."""
        asyncio.get_running_loop().call_later(seconds, self.close, code)

    async def run(self, on_message: Callable[[str | None], None]) -> None:
        """Pass on messages until either side closes. Binary messages arrive as None."""
        jobs = [asyncio.create_task(self._write()), asyncio.create_task(self._read(on_message))]
        try:
            await asyncio.wait(jobs, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)

    async def _write(self) -> None:
        # Sending fails if the browser has just gone, which ends the connection anyway.
        with contextlib.suppress(Exception):
            while isinstance(item := await self._outbox.get(), str):
                await self._socket.send_text(item)
            await self._socket.close(item)

    async def _read(self, on_message: Callable[[str | None], None]) -> None:
        while (event := await self._socket.receive())["type"] != "websocket.disconnect":
            on_message(event.get("text"))
