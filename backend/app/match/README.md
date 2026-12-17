# match

One match, from briefing to results.

## Interface

`Match` has these methods:

- `handle(player, action)`: do something a player asked for. A refused action raises `GameError`
- `move_time_forward()`: change phase when it's time, and pass on finished test runs. Call it often
- `view(player)`: everything one player is allowed to see
- `phase`

It also sends messages through the `send` function it's given. Nothing in it waits.

## What it hides

Phases, votes, twists, shared code, disconnects and scoring. It is the only module that decides who can see what.

Ticket 04 built it up to the start of standup 1. Tickets 05 and 07 add the rest.
