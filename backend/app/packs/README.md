# packs

The companies and their coding tasks.

## Interface

- `create_match(company, players, seed, rules)`: everything for one match. It can take a few seconds, so don't call it from the event loop
- `MatchContent`: the tasks, who plays which, the 20 system orders, and what each task is given for an order
- `TaskContent`: starter code, requirements and visible tests for a round, all 10 tests, its twists, and the correct solution
- `is_correct(returned, answer)`: compares answers fairly, so `40.0` counts as `40`

## What it hides

Tasks, twists, correct solutions, tests, system orders and the checks on them.

## Adding a company

Describe its tasks in a file like `_geronimos.py`, and add it to `PACKS` in `_create.py`. The generator and checks are shared. Until ticket 09, mvideo and blaute play as Geronimos.

Built in ticket 04. Ticket 09 adds the other companies.
