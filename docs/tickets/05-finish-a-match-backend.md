# 05: Finish a whole match (backend)

**Type:** Backend

**Blocked by:** 04

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/01-game-design.md`: everything except imwong and the secret edit
- `docs/02-task-packs.md`: tests and system tests
- `docs/03-api-and-events.md`: messages and phases
- `docs/04-game-state.md`: visibility and cleanup

## What to build

A match runs from briefing to results: three rounds, changing requirements, standups, voting, opened tasks, repair and the final system tests. It also copes with people leaving.

## Modules

`match`. Other modules only change if their interface really has to.

## Acceptance criteria

- [x] Scripted players can finish full matches with 4, 5 and 6 players, ending in both wins and losses
- [x] A whole match can run on a fake clock in seconds
- [x] Each round shows only its 2 visible tests, while all requirements so far stay available
- [x] Ties, skips and changed votes are tested, and nobody is told whether a voted-out player was the imposter
- [x] Voted-out and removed players' tasks open to active players, and several people can edit at once and end with the same code
- [x] In repair only opened tasks accept edits, and repair is skipped if there are none
- [x] 16 of 20 orders wins and 15 loses
- [x] A player returning at 1:59 continues, and at 2:01 they've been removed
- [x] Every row of the disconnect table is tested, including a voted-out player leaving
- [x] **Secrets test:** for every phase and role, recorded messages contain nothing marked "No" in doc 04
- [x] No rooms or timers are left behind after tests

## Not in this ticket

- The imposter's early twist and secret edit, imwong, PM messages (ticket 07)
