# pm

The project manager's messages.

## Interface

- `Pm(company, rng, chances)`: one match's PM
- `Pm.say(moment)`: a line for this moment, or nothing to stay quiet

## What it hides

Jokes, how often they appear and not repeating them. `match` decides when each moment happens.

The jokes are written in `docs/09-pm-messages.md`. After changing them there, change `_lines.py` too. A test compares the two.

Built in ticket 07.
