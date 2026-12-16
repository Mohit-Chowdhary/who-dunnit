from typing import TypedDict

from app.config import Config


class ServerOptions(TypedDict):
    ws_max_size: int
    ws_ping_interval: float
    log_level: str


def server_options(config: Config) -> ServerOptions:
    """The limits that uvicorn enforces for us."""
    return {
        "ws_max_size": config.web.websocket_message_size,
        "ws_ping_interval": config.web.websocket_ping_every,
        "log_level": "info",  # Never debug: that logs cookies, which hold session tokens
    }
