from typing import Any

from pydantic import TypeAdapter

from app.web._app import create_app
from app.web._connections import CloseCode
from app.web._messages import ServerMessage


def build_contract() -> dict[str, Any]:
    """Describe every endpoint and WebSocket message, in OpenAPI format.

    OpenAPI can't describe WebSockets, so their messages are added as extra schemas.
    """
    contract = create_app().openapi()
    messages = TypeAdapter[ServerMessage](ServerMessage).json_schema(
        mode="serialization", ref_template="#/components/schemas/{model}"
    )
    schemas = contract["components"]["schemas"]
    for name, schema in messages.pop("$defs").items():
        if schemas.setdefault(name, schema) != schema:
            raise ValueError(f"Endpoints and messages disagree about {name}")
    schemas["ServerMessage"] = messages | {
        "description": "Everything the server sends over the WebSocket. Check `type`."
    }
    contract["x-websocket"] = {
        "path": "/ws",
        "close_codes": {code.name: code.value for code in CloseCode},
    }
    return contract
