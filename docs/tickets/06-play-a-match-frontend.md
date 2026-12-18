# 06: Play a whole match (frontend)

**Type:** Frontend

**Blocked by:** 03, 05

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- **Every image and note in `docs/ui-references/`**
- `docs/11-design-spec.md`
- `docs/05-screens.md`: briefing to reconnecting
- `docs/03-api-and-events.md`: WebSocket, code editing, autosave
- `docs/01-game-design.md`: match flow, voting, disconnects

## What to build

Real people can play a full match in the browser: briefing, coding, standups, voting, opened tasks with live cursors, repair, results and reconnecting.

Show the user the coding screen first, then standup, then results. Get approval for each before starting the next.

## Modules

`client`, `editor` and `ui`.

## Acceptance criteria

- [x] 4 browser profiles can finish a full Geronimos match
- [x] **Refreshing while typing keeps all code**, even an edit made just before the refresh
- [x] An old browser copy never brings back code after a round has ended
- [x] The editor shows Saving or Saved, and locks when time is up
- [x] Opened tasks show named live cursors
- [x] Reconnecting, removed, voted-out and early final vote screens all work
- [x] Test results use an icon and a word, not colour alone
- [x] Timers match the server after a refresh
- [x] Player names, code and output are always shown as plain text
- [x] The user approved the coding, standup and results screens against the references
- [x] No emojis, works with a keyboard, and phones show the use-a-computer message

## Not in this ticket

- imwong, imposter tools, PM messages, company themes (ticket 08)
