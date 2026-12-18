# 09: mvideo and blaute (backend)

**Type:** Backend

**Blocked by:** 07

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/08-more-packs.md`
- `docs/10-twist-values.md`: mvideo, blaute and word lists
- `docs/02-task-packs.md`: shared rules, tests and imwong

## What to build

The host can pick mvideo or blaute, or leave it on random, and play a full match with that company's tasks, twists and imwong answers.

## Modules

`packs` and `imwong` only. Adding a company shouldn't need changes to the engine or `match`.

## Acceptance criteria

- [x] Scripted players can finish a full match with each company
- [x] The doc 08 example orders give $140 and $565
- [x] 1,000 seeded matches per company pass the same checks as ticket 04
- [x] 1,000 imwong answers per company pass the same checks as ticket 07
- [x] `machine_learn` twists never change the cutoff rule
- [x] Random picks all three companies

## Not in this ticket

- Themes (ticket 08)
