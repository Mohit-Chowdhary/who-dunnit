# web

The thin layer between browsers and the game.

## Interface

- `create_app()`: build the FastAPI app
- `build_contract()`: describe every endpoint and message
- `server_options()`: limits that uvicorn enforces

## What it hides

Endpoints, cookies, the WebSocket, and turning errors into responses. It contains **no game rules**: it passes actions to `rooms` and `match`, and sends back what they return.

Every endpoint must be `async def`, so that actions happen one at a time.
