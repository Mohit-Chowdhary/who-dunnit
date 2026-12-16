# 07 - Implementation plan

How the project is built: tools, structure, code rules and the order of tickets.

- **What each ticket must do:** `tickets/`
- **Progress:** `../state.md`
- **Game rules:** the other docs. If this plan disagrees with one, the other doc wins.

## Tools

| Part | Choice |
|---|---|
| Backend | Python 3.13, FastAPI, pytest, Ruff, type checking |
| Frontend | React, TypeScript, Vite, Vitest |
| Code editor | CodeMirror 6 |
| Shared editing and autosave | Yjs in the browser, pycrdt on the server |
| Full-match browser tests | Playwright, with several browser contexts as players |
| Sandbox | Docker, with gVisor on the real server |
| Web server | Caddy |

## Structure

```
backend/
  app/
    web/        endpoints and WebSocket. Thin, no game rules
    rooms/
    match/
    packs/
    sandbox/    sends code to the sandbox service
    imwong/
    pm/
    config.py   every timer and limit
    errors.py   every error code
  tests/        includes scripted players
  run.py        starts the server
sandbox/        the separate service that runs player code
contract/       generated endpoint and message formats
frontend/
  src/
    client/
    editor/     added in ticket 06
    ui/         pages, panels and themes
  e2e/          tests in several real browsers
deploy/
tools/          the check command and its project-specific checks
docs/
state.md
```

## Modules

Few modules, each doing a lot behind a small interface. Other code may only use the interface, never the files inside.

### Backend

| Module | Interface | What it hides |
|---|---|---|
| `rooms` | create, join, leave, change settings, start, find player | Seats, hosts, tokens, locks, expiry |
| `match` | handle an action, move time forward, get one player's view | Phases, votes, twists, shared code, disconnects, scoring, **who can see what** |
| `packs` | create match content from company, player count and seed | Tasks, twists, tests, system orders, all the checks |
| `sandbox` | run this code with these inputs | Queue, containers, limits, crashes |
| `imwong` | answer for this task and round | Templates, mistakes, checking |
| `pm` | pick a message for this moment, or stay quiet | Jokes, frequency, no repeats |

### Frontend

| Module | Interface | What it hides |
|---|---|---|
| `client` | current state, send an action | Endpoints, WebSocket, reconnecting, server clock |
| `editor` | show this task, editable or not | CodeMirror, Yjs, cursors, autosave |
| `ui` | pages | Panels, themes, icons |

Before adding a new module, check whether an existing one should do the job. If deleting a module wouldn't make anything harder, it shouldn't exist.

## Code rules

- Game rules go in `match`, `packs`, `imwong` or `pm`, never in `web` or the frontend.
- Every message to a player comes from `match`'s player view, so secrets are handled in one place.
- Pass time and randomness in, so tests can skip timers and repeat a match.
- Timers and limits go in `config.py`, never typed into other files.
- Files inside a module start with `_`. Other modules import only from the module itself, such as `from app.rooms import ...`. The check command enforces this.
- Test modules through their interface, not their insides.
- No emojis anywhere on the website.

## Tickets

Each ticket is a working piece that can be tried on its own. Frontend and backend are separate, so a backend ticket proves its feature using **scripted players** on the real server. The matching frontend ticket then lets real people use it.

| Ticket | Type | Blocked by |
|---|---|---|
| 01 Project scaffolding | Setup | User approval |
| 02 Lobby | Backend | 01 |
| 03 Lobby | Frontend | 02, UI references |
| 04 Code and score a task | Backend | 02 |
| 05 Finish a whole match | Backend | 04 |
| 06 Play a whole match | Frontend | 03, 05 |
| 07 Sabotage, imwong, PM | Backend | 05 |
| 08 Sabotage, imwong, PM, themes | Frontend | 06, 07 |
| 09 mvideo and blaute | Backend | 07 |
| 10 Put it online | Hosting | 08, 09, servers and domain |

```
01 -> 02 -> 04 -> 05 -> 07 -> 09 --+
       |           |     |         +-> 10
       +--> 03 ----+-> 06 -> 08 ---+
                         (08 also needs 07)
```

**Can run at the same time:** 03 with 04 or 05, 06 with 07, and 08 with 09.

All backend tickets can be finished without UI references. No frontend ticket can start without them.

## Testing

1. Run the one check command for the part you changed.
2. Backend: run the scripted players.
3. Frontend: play the change in a real browser. Two tabs count as one player, so use separate browser profiles.
4. If messages or phases changed, run the secrets test from ticket 05.

## Biggest risks

| Risk | Plan |
|---|---|
| Player code escapes the sandbox | Separate server, strict limits and attack tests |
| Secrets leak to the browser | One player view and the secrets test |
| Round-end scoring is slow | Measured in tickets 04 and 10 |
| A ticket is too big for one session | 04, 05 and 07 are the largest. Stop at a working point, log what's left, and continue in a new session |
| Rounds are too short, or the game isn't fun | Play by hand early, and adjust timers in `config.py` |
