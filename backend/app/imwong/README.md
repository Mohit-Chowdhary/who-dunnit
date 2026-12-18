# imwong

The confident chatbot that is usually wrong.

## Interface

- `answer(task, round_number, rng, correct_chance)`: a message and code for round 2 or 3. It takes under a millisecond

## What it hides

Templates, mistakes and checking each answer before it is shown.

Checking runs imwong's own code inside this process, which is safe because nothing from players is in it. Templates are only given what the player can already read. The hidden tests are used for checking, never for writing.

## Adding a company

Write a template for each task in a file like `_geronimos.py`, and add it to `TEMPLATES` in `_answer.py`. Every twist needs a right way and several wrong ones, under the twist's name from `packs`.

Built in ticket 07. Ticket 09 adds the other companies.
