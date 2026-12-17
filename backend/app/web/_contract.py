from typing import Any

from pydantic import TypeAdapter

from app.web._app import create_app
from app.web._connections import CloseCode
from app.web._messages import PlayerMessage, ServerMessage


def build_contract() -> dict[str, Any]:
    """Describe every endpoint and WebSocket message, in OpenAPI format.

    OpenAPI can't describe WebSockets, so their messages are added as extra schemas.
    """
    contract = create_app().openapi()
    template = "#/components/schemas/{model}"
    from_server = TypeAdapter[ServerMessage](ServerMessage).json_schema(
        mode="serialization", ref_template=template
    )
    from_player = PlayerMessage.json_schema(mode="validation", ref_template=template)
    schemas = contract["components"]["schemas"]
    for messages in (from_server, from_player):
        for name, schema in messages.pop("$defs").items():
            if schemas.setdefault(name, schema) != schema:
                raise ValueError(f"Endpoints and messages disagree about {name}")
    schemas["ServerMessage"] = from_server | {
        "description": "Everything the server sends over the WebSocket. Check `type`."
    }
    schemas["PlayerMessage"] = from_player | {
        "description": "Everything a player can send over the WebSocket."
    }
    contract["x-websocket"] = {
        "path": "/ws",
        "close_codes": {code.name: code.value for code in CloseCode},
    }
    return contract
