# 07: Sabotage, imwong and the PM (backend)

**Type:** Backend

**Blocked by:** 05

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/01-game-design.md`: the imposter, imwong, deadline moved closer
- `docs/02-task-packs.md`: imwong
- `docs/09-pm-messages.md`
- `docs/03-api-and-events.md`: secret edit and code editing

## What to build

The match becomes fun. The imposter sees their next twist early and gets one secret edit. imwong offers confident bad code. The PM brings twists, reacts to results and sometimes moves the deadline.

## Modules

`imwong` and `pm`, connected to `match`.

## Acceptance criteria

- [x] Only the imposter receives their next twist and the secret edit tools
- [x] The secret edit works once, only in the first half of round 3, keeps the victim's typing, and is refused if the line has changed
- [x] In 1,000 Geronimos answers, all pass both visible tests, about 15% are fully correct, and none contain hidden inputs or future twists
- [x] imwong unlocks halfway through round 2, and each player gets one answer per allowed phase
- [x] No PM line repeats in a match, and how often they appear matches doc 09
- [x] IPO callouts only appear in blaute rounds 1 and 3
- [x] PM messages never hint at the imposter
- [x] "Deadline moved closer" cuts the next timer to 75%, and halfway points move too
- [x] The secrets test from ticket 05 still passes with the new messages

## Not in this ticket

- mvideo and blaute tasks (ticket 09)
- Screens (ticket 08)
