# 04: Code and score a task (backend)

**Type:** Backend

**Blocked by:** 02

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/02-task-packs.md`: everything except imwong
- `docs/10-twist-values.md`: Geronimos and word lists
- `docs/06-security-hosting.md`: player code and container limits
- `docs/03-api-and-events.md`: how code editing works, autosave
- `docs/04-game-state.md`

## What to build

After start, each player gets a role and a Geronimos task. They can write code, run the 2 visible tests, refresh without losing anything, and get a score out of 10 when round 1 ends.

Player code runs only in the locked-down sandbox. The whole match, including twists, hidden tests and the 20 system orders, is created from one seed.

## Modules

`packs` (engine and Geronimos), `sandbox`, and the first part of `match`.

## Acceptance criteria

- [x] Scripted players can finish round 1 and receive correct scores
- [x] The doc 02 example order gives $208, and all trivial tests pass
- [x] 1,000 seeded matches with 4, 5 and 6 players pass all 5 checks, with each twist mattering in 3 or 4 of the 20 orders. The slowest time is recorded
- [x] **Refreshing keeps all code**, including edits sent just before the refresh
- [x] Edits after the round ends are refused
- [x] Endless loops, huge memory, many processes, huge output, network and file access are all stopped
- [x] An endless loop on one input keeps the results of earlier inputs
- [x] Correct answers are never sent to the sandbox, and printed output can't be mistaken for an answer
- [x] `40.0` counts as `40`
- [x] Slow or failed runs count as failed, and the match still moves on
- [x] Other players never receive your role, private code or hidden tests

## Not in this ticket

- Standups, twists in later rounds, voting (ticket 05)
- mvideo and blaute (ticket 09)
