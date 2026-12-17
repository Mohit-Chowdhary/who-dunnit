# match

One match, from briefing to results.

## Interface

`Match` has these methods:

- `handle(player, action)`: do something a player asked for. A refused action raises `GameError`
- `move_time_forward()`: change phase when it's time, and pass on finished test runs. Call it often
- `view(player)`: everything one player is allowed to see
- `set_connected(player, connected)`: their live connection opened or closed
- `status(player)`: connected, reconnecting, removed or voted out
- `phase`

It also sends messages through the `send` function it's given. Nothing in it waits.

## What it hides

Phases, votes, twists, shared code, disconnects and scoring. It is the only module that decides who can see what.

Built in tickets 04 and 05. Ticket 07 adds the sabotage, imwong and the PM.
