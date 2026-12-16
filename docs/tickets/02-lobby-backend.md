# 02: Create and join a lobby (backend)

**Type:** Backend

**Blocked by:** 01

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/03-api-and-events.md`: identity, endpoints, WebSocket
- `docs/04-game-state.md`
- `docs/06-security-hosting.md`: limits and web safety
- `docs/01-game-design.md`: setup and lobby settings

## What to build

Players can create a room, join by code, see each other live, change settings, leave and start. Refreshing keeps their seat.

Also build **scripted players**: a small test tool that plays through the real endpoints and WebSocket. Every later backend ticket uses it to prove its feature works from start to finish.

Export the endpoint and message formats as a generated contract file, so the frontend never has to guess them.

## Modules

`rooms`, plus the thin web layer.

## Acceptance criteria

- [x] Scripted players can create, join, change settings, leave and start through the real server
- [x] 10 players joining at once fill only 6 seats
- [x] Every error code in doc 03 has a test
- [x] A second `/create` returns the same room, and joining another room while in one is refused
- [x] If the host leaves, the next player becomes host
- [x] Reconnecting restores the same player, and a second tab replaces the first
- [x] Lobby cleanup rules in doc 04 pass with a fake clock
- [x] Rate limits work, and requests from other sites are refused
- [x] Session tokens never appear in any message or log
- [x] The contract file is generated, and a check fails if it's out of date

## Not in this ticket

- What happens after start (ticket 04)
- Screens (ticket 03)
