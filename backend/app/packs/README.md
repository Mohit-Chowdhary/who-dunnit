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

Describe its tasks in a file like `_geronimos.py`, and add it to `PACKS` in `_create.py`. The generator and checks are shared. `random_order` is given `solve`, for order fields that depend on correct answers, such as one slot for each chip.

Built in tickets 04 and 09.
