# 03 - API and events

Draft based on your endpoint ideas. Normal endpoints handle the lobby, and one WebSocket handles the match.

## Identity

- `/create` and `/join` set a cookie with a random session token if the browser doesn't have one.
- The browser also keeps the nickname in localStorage, only to prefill the form.
- Other players only ever see a public `player_id`, never the token.

## Endpoints

| Endpoint | Sends | Returns |
|---|---|---|
| `POST /create` | `nickname` | `room_id`, `expires_at` |
| `POST /join` | `room_id`, `nickname` | Room details |
| `POST /leave` | Nothing | Success. Lobby or results only |
| `POST /settings` | Timer lengths, company | Updated settings. Host only, lobby only |
| `POST /start` | Nothing | Success. Host only |
| `GET /me` | Nothing | Your current room and phase, or no room |

### `POST /create`
- If you're already in a room, returns that room instead of making a new one.
- The room expires in 10 minutes unless the match starts.

### `POST /join`
- Allowed once every 2 seconds.
- If you're already in this room, you get your old seat back.
- If you're in another room, you must leave it first.
- Checking for space and adding the player happen in one step, so two people can't take the last seat.
- Nicknames must be unique within the room.

### `POST /leave`
- If the host leaves, the player who joined next becomes host.
- At the results, the others still see the name of someone who left.

A player removed for disconnecting loses their seat straight away, so they can join another room.

### `POST /settings`
- The server checks every value against the allowed ranges, then sends `room_updated` to everyone.

### `POST /start`
- Needs 4-6 connected players.
- Only works once, even if double-clicked.

### Errors

All errors look like this:

```json
{ "error": "ROOM_FULL", "message": "This room already has 6 players." }
```

| Code | Status | When |
|---|---|---|
| `ROOM_NOT_FOUND` | 404 | Wrong or expired code |
| `ROOM_FULL` | 409 | 6 players already |
| `NAME_TAKEN` | 409 | Nickname already used in the room |
| `ALREADY_IN_ROOM` | 409 | You're in a different room |
| `NOT_IN_ROOM` | 409 | Leaving or starting without a room |
| `MATCH_STARTED` | 409 | Joining, starting or changing settings after the match began, or leaving during it |
| `NOT_HOST` | 403 | Someone else tried to start or change settings |
| `BAD_PLAYER_COUNT` | 409 | Fewer than 4 connected players |
| `TOO_FAST` | 429 | Cooldown or rate limit |
| `BAD_INPUT` | 422 | Missing or invalid data |
| `WRONG_SITE` | 403 | The request came from another website |
| `NOT_NOW` | WebSocket only | Not allowed in this phase, or not your task |
| `CODE_TOO_LONG` | WebSocket only | The edit would make the code too long. It wasn't saved |
| `LINE_CHANGED` | WebSocket only | The secret edit's line isn't `old_text` any more. It can still be used |

## WebSocket: `/ws`

The cookie identifies the player. A new connection replaces that player's old one, so two tabs count as one player.

The server closes the connection with one of these codes:

| Code | Meaning | The browser should |
|---|---|---|
| 4001 | Another tab took over | Not reconnect, or the tabs would keep replacing each other |
| 4002 | You're no longer in a room. You left, it was deleted, or you never joined one | Go to the home page |

After any other close, reconnect.

Messages are JSON with a `type`:

```json
{ "type": "vote", "target": "p3" }
```

### Player sends

| Type | Data | Allowed when |
|---|---|---|
| `task_edit` | `task`, Yjs update | Your own task during rounds, or an opened task during rounds and repair |
| `cursor` | `task`, `anchor`, `head` | Opened tasks you can edit. Character positions, the same number if nothing is selected |
| `run_tests` | `task` | Rounds and repair, for a task you can edit |
| `ask_imwong` | `task` | After imwong unlocks |
| `vote` | `target`, or `null` to skip | Standup 2, final standup, early final vote |
| `view_target` | `target` | Imposter only, while the secret edit is available |
| `secret_edit` | `target`, `line`, `old_text`, `new_text` | Same as `view_target`. Lines count from 1. Rejected if that line no longer matches `old_text` |

### Server sends to everyone in the room

| Type | Data |
|---|---|
| `room_updated` | Players, host, settings, phase, who is connected |
| `phase_changed` | `phase`, `ends_at`. Sent again with the same phase if its end moves |
| `player_status` | `player_id`, and connected, reconnecting, removed or voted out |
| `standup_data` | Scores and requirements. Code too, from standup 2 |
| `vote_result` | `out`: who is out, or `null` |
| `task_opened` | Task, code, visible tests. Sent again when each round and repair starts, because the requirements and tests change |
| `task_edit` | Edits to an opened task |
| `cursor` | Whose, which task, and where. Each player has one cursor, so a new position replaces the old one, even in another task |
| `pm_message` | The PM's text, which can have more than one line. When a twist arrives, also the new rule for your own task. `callout` marks the passing IPO jokes |
| `imwong_unlocked` | Nothing |
| `game_over` | Winner, reason, imposter, which of the 20 orders passed, every task's twists, the secret edit, PM ending |

### Server sends to one player

| Type | Data |
|---|---|
| `state_sync` | Everything that player may see. Sent on every connect. Also has the server's clock, the allowed timer ranges and the minimum players |
| `your_role` | Civilian or imposter |
| `your_task` | Requirements so far, starter code, 2 visible tests. Sent when each round and repair starts, unless your task has been opened |
| `twist_peek` | The imposter's own next twist |
| `secret_edit_tools` | Until when the imposter can use the secret edit. Sent when round 3 starts, and again with `null` once it's used |
| `target_code` | The chosen victim's current code, for the imposter. Ask again to see newer code |
| `code_saved` | `task`, and which edits the server now has. Sent after every accepted edit |
| `test_result` | Visible test results and any printed output or error |
| `imwong_answer` | Message and code |
| `task_edit` | An edit to your own private task that you didn't make, such as a secret edit |
| `error` | Same format as endpoint errors |

### How code editing works

Every task is one shared Yjs document on the server. The server decides who receives its updates: only the owner while it's private, and every player in the room once it's open. Voted-out players can view but not edit. This uses one system for private code, opened tasks and secret edits, and a secret edit can't wipe out what the victim is typing.

The victim's browser does receive the secret edit. The screen must not show an alert, but a player watching dev tools could notice.

### Autosave

- Every edit is sent to the server within about half a second, and the server keeps the latest code for the whole match.
- After each edit the server replies `code_saved`, with the Yjs state vector of its copy. If the browser has anything beyond that, an edit went missing, so it sends the difference. This also decides between "Saving" and "Saved".
- A refused edit changes nothing on the server. The browser can send the difference again once the code is allowed, such as after making it shorter.
- If edits from before a refresh arrive after the new page has connected, the server sends that page another `state_sync`. The browser should merge it in, not replace its copy.
- The browser also keeps its own copy, in case the tab closes before the last edit is sent.
- After a refresh, `state_sync` sends the server's copy, and any unsent edits from the **same round** are merged in.
- If the round has already ended, the browser throws its copy away and uses the server's. Nobody can add code after time is up.
- The browser deletes its copy when the match ends, or when the player is voted out or removed.

The Yjs document keeps its text under the name `code`. Updates and state vectors are sent as base64.

## Phases

When a round's time is up, editing locks at once but the phase doesn't change until every score is in. That usually takes about a second, and never more than 30. Anything unfinished by then counts as failed. The system tests work the same way, but get 60 seconds because the functions run one after another.

`lobby` → `briefing` → `round_1` → `standup_1` → `round_2` → `standup_2` → `round_3` → `final_standup` → `repair` → `system_tests` → `results`

`early_final_vote` can follow `briefing`, `round_1` or `standup_1`, and goes straight to `results`.

The server checks the phase, role and task on every message. It never trusts the browser for these.
