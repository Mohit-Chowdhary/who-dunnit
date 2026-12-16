# 04 - Game state

There is no database. The server keeps live rooms in memory, and the browser keeps three small things.

## In the browser

| Where | What |
|---|---|
| Cookie | Random session token |
| localStorage | Last nickname used |
| IndexedDB | Backup copy of the code you can edit, with its room and round. See "Autosave" in `03-api-and-events.md` |

## In server memory

### Room
| Field | Notes |
|---|---|
| `room_id` | 6 random characters, avoiding lookalikes such as 0 and O |
| `host` | A `player_id` |
| `players` | Up to 6 |
| `created_at`, `expires_at` | For cleanup |
| `settings` | Timer lengths and company |
| `match` | Empty while in the lobby |

### Player
| Field | Notes |
|---|---|
| `player_id` | Public ID |
| `token` | Private, links the cookie to this player |
| `nickname` | Sent by the browser on create or join |
| `status` | Connected, reconnecting, removed or voted out |
| `disconnected_at` | For the 2-minute limit |
| `role` | Civilian or imposter |
| `secret_edit_used` | Imposter only |
| `imwong_used` | Phases in which they've used it |

### Match
| Field | Notes |
|---|---|
| `phase`, `ends_at` | Controlled by the server |
| `tasks` | One per player |
| `company` | Geronimos, mvideo or blaute |
| `deadline_cut` | True if the next timer is cut to 75% |
| `pm_lines_used` | So the PM doesn't repeat a joke |
| `votes` | Player, standup, target |
| `system_orders` | The 20 generated orders and answers |
| `result` | Winner, reason and score |

### Task
| Field | Notes |
|---|---|
| `name` | Such as `order_cost` |
| `owner` | A `player_id` |
| `is_open` | True after the owner is voted out or removed |
| `twists` | Twist 1 and twist 2 with their chosen numbers |
| `tests` | 10 inputs and answers |
| `doc` | Live shared document holding the code. The last saved code is read from it |
| `standup_copies` | Code and score from each standup |

## How it fits together

- A room has 4-6 players and at most one match.
- A match has one task per player.
- A task has 1 owner, 2 twists and 10 tests.
- Each player has at most one vote per standup.

## Who can see what

The server must never send anything marked "No".

| Data | Owner | Other players | Imposter |
|---|---|---|---|
| Session token | Own cookie only | No | No |
| Roles | Own only | No, until results | Own only |
| Current requirements | Yes | At standups, or if open | Same as others |
| Next twist | No | No | Own task only, one round early |
| 2 visible tests | Yes | Only if open | Same as others |
| Hidden tests and answers | No | No | No |
| Code being typed | Yes | Only if open | Also the chosen victim's code, while using the secret edit |
| Scores | At standups | At standups | Same as others |
| Standup code copies | From standup 2 | From standup 2 | Same as others |
| Individual votes | Own only | No, only the result | Same as others |

## When things are deleted

| Situation | Delete |
|---|---|
| Lobby not started after 10 minutes | Room |
| Lobby empty for 60 seconds | Room |
| Results shown for 10 minutes | Room |
| Nobody connected during a match for 2 minutes | Room |
| Match runs 15 minutes past its total timer length | Room, as a safety limit |

Deleting a room deletes its players, nicknames, code and votes.

## Things to know

- Restarting the server ends all live matches.
- Run one FastAPI process. A second one would have its own memory and wouldn't know about the first one's rooms.
- Handle actions in each room one at a time, so two joins, starts or phase changes can't clash.
