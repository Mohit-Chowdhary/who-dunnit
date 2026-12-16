# Sandbox service

Runs player code in locked-down containers, on its own server. The game talks to it only through `backend/app/sandbox`.

- It must never import anything from the game server.
- It must never receive correct answers.

Built in ticket 04.
