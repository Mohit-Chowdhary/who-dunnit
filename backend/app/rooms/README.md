# rooms

Lobbies and the people in them.

## Interface

`Rooms` has these methods. Each identifies the player by their session token:

- `create`, `join`, `leave`, `change_settings`, `start`
- `connect`, `disconnect`: their live connection opened or closed
- `find`: their seat, or nothing
- `act`, `match_view`: do something in the match, or see it
- `move_time_forward`: let every match check its timers
- `tidy`: delete rooms that are out of time

A refused action raises `GameError`. Call it from one thread only: actions never wait, so they can't clash.

## What it hides

Seats, hosts, tokens, locks and expiry.

Built in ticket 02. Ticket 04 added the match, and ticket 05 added removed players and the results.
