# Sandbox service

Runs player code in locked-down containers, on its own server. The game talks to it only through `backend/app/sandbox`.

- It must never import anything from the game server.
- It must never receive correct answers.

- `service.py`: the one endpoint, `POST /run`, which needs the shared secret.
- `containers.py`: starts a container for each job, enforces the limits and cleans up.
- `runner.py`: runs inside the container, next to the player's code.

Start it with the command in `state.md`. Docker must be running. The tests in `tests/` attack the real thing.

Built in ticket 04.
