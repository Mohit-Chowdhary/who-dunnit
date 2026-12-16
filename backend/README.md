# Backend

The game server. Each folder in `app/` is one module with its own README.

**Import rule:** other modules may only use `from app.rooms import ...`, never a file inside `rooms`. Files inside a module start with `_`. The check command enforces this.

Only `web` and `main.py` may use FastAPI.

`run.py` starts the server. `tests/scripted_players.py` plays through the real server, and every backend ticket uses it.
