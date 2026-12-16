from urllib.parse import urlsplit

from fastapi.responses import JSONResponse
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.websockets import WebSocketClose

from app.errors import ErrorCode
from app.web._messages import ErrorResponse


class OwnSiteOnly:
    """Refuses requests and WebSockets started by other websites.

    Browsers always say where a POST or WebSocket came from, and pages can't fake it.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan" or _is_own_site(HTTPConnection(scope)):
            await self._app(scope, receive, send)
        elif scope["type"] == "websocket":
            await WebSocketClose()(scope, receive, send)
        else:
            error = ErrorResponse(
                error=ErrorCode.WRONG_SITE, message="That request came from another website."
            )
            await JSONResponse(error.model_dump(), 403)(scope, receive, send)


def _is_own_site(connection: HTTPConnection) -> bool:
    origin = connection.headers.get("origin")
    if origin is None:  # Browsers leave it out when a page reads from its own site
        return connection.scope.get("method") in {"GET", "HEAD"}
    return urlsplit(origin).netloc.lower() == connection.headers.get("host", "").lower()
