# Who Dunnit: state

**Read this file first, before doing anything.** It tracks progress across all chat sessions.

- What to build and how to check it: `docs/tickets/`
- Tools, structure and code rules: `docs/07-implementation-plan.md`
- Rules for agents: `CLAUDE.md`

## Right now

| | |
|---|---|
| **Stage** | Real players can play a whole match in the browser, with sabotage, imwong, the PM and all three companies, each with its own tasks and theme |
| **Coding allowed?** | **Yes.** Approved by the user on 2026-12-17 |
| **Next ticket** | 10, once the user has chosen servers and a domain |
| **Last updated** | 2026-12-19, session `2026-12-19-more-companies` |

## Tickets

| Ticket | Type | Blocked by | Status | Session | Proof or notes |
|---|---|---|---|---|---|
| [01 Scaffolding](docs/tickets/01-scaffolding.md) | Setup | User approval | REVIEW | `2026-12-17-scaffolding` | 18 tests and all checks pass. Only the first commit is left |
| [02 Lobby](docs/tickets/02-lobby-backend.md) | Backend | 01 | DONE | `2026-12-17-lobby` | 87 tests and all checks pass. Also tried in a real browser |
| [03 Lobby](docs/tickets/03-lobby-frontend.md) | Frontend | 02, UI references | DONE | `2026-12-17-design` | 48 quick tests and 4 real browser tests pass. The user approved the pages |
| [04 Code a task](docs/tickets/04-code-a-task-backend.md) | Backend | 02 | DONE | `2026-12-17-code-a-task` | 190 tests and all checks pass. 3,000 matches checked, slowest created in 6.8 seconds. Scoring 6 players took 0.8 seconds |
| [05 Finish a match](docs/tickets/05-finish-a-match-backend.md) | Backend | 04 | DONE | `2026-12-17-finish-a-match` | 344 tests and all checks pass. A whole match with real code takes about 14 seconds on a fake clock |
| [06 Play a match](docs/tickets/06-play-a-match-frontend.md) | Frontend | 03, 05 | DONE | `2026-12-17-play-a-match` | 70 quick tests and 10 real browser tests pass. The user approved the screens |
| [07 Sabotage and jokes](docs/tickets/07-sabotage-and-jokes-backend.md) | Backend | 05 | DONE | `2026-12-18-sabotage` | 402 tests and all checks pass. Of 1,000 imwong answers, all passed both visible tests and 16.3% were correct |
| [08 Sabotage and jokes](docs/tickets/08-sabotage-and-jokes-frontend.md) | Frontend | 06, 07 | DONE | `2026-12-18-sabotage-screens` | 88 quick tests and 14 real browser tests pass. The user approved the themes |
| [09 More companies](docs/tickets/09-more-companies-backend.md) | Backend | 07 | DONE | `2026-12-19-more-companies` | 442 tests and all checks pass. 1,000 matches checked for each company and number of players, slowest created in 11 seconds on a busy computer |
| [10 Go online](docs/tickets/10-go-online.md) | Hosting | 08, 09, servers and domain | TODO | | |

**Statuses:** TODO, IN PROGRESS, BLOCKED (say why), REVIEW (waiting for the user), DONE

### For the user
| Task | Status | Notes |
|---|---|---|
| Approve the tickets and the start of coding | DONE | 2026-12-17 |
| Provide UI references | DONE | 2026-12-17 |
| Approve the design spec | DONE | 2026-12-17 |
| Play one match by hand with friends | TODO | Best before ticket 05 |
| Choose servers and a domain | TODO | Needed before ticket 10 |

## How to use this file

**Starting**
1. Read this whole file, then your ticket and everything in its "Read first" list.
2. Pick a ticket whose blockers are all DONE. Don't take one that's IN PROGRESS.
3. Set it to IN PROGRESS with your session name **before** writing code. Use the date and a short topic, such as `2026-12-20-lobby`.

**Working**
4. Do one ticket per session, and stay inside it. Never mix frontend and backend.
5. If a frontend ticket needs a backend change, don't make it. Add it to Known problems and tell the user.
6. If the user changes a game rule, update its doc first, then add it to Decisions.
7. Reread this file just before editing it, and change only your own row. Another session may have updated it.

**Finishing**
8. Tick a criterion in the ticket file only after checking it.
9. Set DONE only when every criterion is ticked. Add proof, such as `42 tests passed`.
10. If you stop early, leave it IN PROGRESS and write exactly what's left in the session log.
11. Update "Right now" and add a session log entry.

If a ticket has been IN PROGRESS with no log entry for over a day, ask the user before taking it.

## Open questions for the user

Don't decide these yourself.

1. What ranges can the host choose for each timer? Until this is decided, keep temporary ranges in `config.py`.
2. Should someone who closes their tab in the **lobby** lose their seat after a while? The docs only cover matches. For now they keep it until the room is deleted, so a host who vanishes blocks the start, and the room can't be used.
## Decisions

Newest first. The docs hold the full rules.

| Date | Decision |
|---|---|
| 2026-12-17 | The browser's backup of code is kept in localStorage, not IndexedDB, which lost the last letters typed before a refresh. See doc 04 |
| 2026-12-17 | Not voting isn't a skip, and you can't vote for yourself. See doc 01 |
| 2026-12-17 | Nobody is removed after the final vote, including during repair. See doc 01 |
| 2026-12-17 | Round 1 only ends early when too few players remain. See doc 01 |
| 2026-12-17 | Lobby timers are sliders in 5-second steps, not dropdowns. See doc 11 |
| 2026-12-17 | The design spec is approved, including a light "old computer" look and a "Private notes" tab for everyone |
| 2026-12-17 | The frontend uses React and TypeScript |
| 2026-12-17 | The code editor has a black background in every theme. See doc 11 |
| 2026-12-17 | The home page and lobby explain how to play, without revealing the game's surprises. See doc 05 |
| 2026-12-17 | Code is shown in Comic Sans, so it feels less serious. See doc 11 |
| 2026-12-17 | The coding screen is split like LeetCode, and PM messages have their own space. See doc 05 |
| 2026-12-17 | Every player gets a different default 16x16 picture. Players can't draw their own. See doc 05 |
| 2026-12-17 | Nicknames are at most 12 characters, changed from 16. See doc 06 |
| 2026-12-17 | The game is called Who Dunnit |
| 2026-12-17 | Code saves automatically and survives a refresh. See doc 03 |
| 2026-12-17 | Work is split into as few tickets as possible. Each is a working piece, and never mixes frontend and backend |
| 2026-12-17 | Frontend work always uses the references and design spec, so it can't start without them |
| 2026-12-17 | No emojis in the frontend. This is a design rule, with no automatic check |
| 2026-12-17 | Company colours chosen. See doc 05 |
| 2026-12-17 | Disconnected players are removed after 2 minutes, changed from 60 seconds |
| 2026-12-17 | The losing headline is "Imposters win" |
| 2026-12-17 | The PM no longer says "muhehehe" |
| 2026-12-17 | IPO jokes appear as casual callouts while coding |
| 2026-12-17 | All code editing uses shared Yjs documents, so secret edits don't erase typing |
| 2026-12-17 | All functions in a pack connect and end in one answer. 16 of 20 orders must pass |
| 2026-12-17 | `machine_learn` twists only change the letters and words rules, never the cutoff |
| 2026-12-17 | The chatbot is called imwong |
| 2026-12-17 | Players talk on Discord, with no typing in standups |
| 2026-12-16 | No accounts, database or Redis |
| 2026-12-16 | Players write Python only |
| 2026-12-16 | FastAPI backend, running as one process |

## Known problems

Add bugs here with the task they belong to, and remove them once fixed.

- **Backend, found in ticket 06:** an opened task doesn't say whose it was, so until a standup shows it, its tab just says "An opened task". Adding the owner's `player_id` to `TaskView` would fix it.
- **Backend, found in ticket 06:** `player_status` doesn't say when someone disconnected, and the browser isn't told the 2-minute limit, so others see "Reconnecting..." without the countdown from doc 05.

## Commands

Run these from the project folder in PowerShell.

Install once:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

Check everything in the backend and sandbox. Docker must be running:

```powershell
.venv\Scripts\python tools/check.py
```

Fix formatting:

```powershell
.venv\Scripts\python -m ruff format backend sandbox tools
```

Update the contract file after changing an endpoint or message:

```powershell
.venv\Scripts\python -m tools.contract
```

Start the server, then open http://localhost:8000/health. Use this instead of `uvicorn` directly, which would skip the message limits:

```powershell
.venv\Scripts\python backend/run.py --reload
```

Start the sandbox in a second terminal, or every test run fails. Docker must be running:

```powershell
.venv\Scripts\python -m sandbox.run
```

Check 1,000 matches for each number of players, which takes a few minutes:

```powershell
$env:MATCHES=1000; .venv\Scripts\python -m pytest -s -k seeded; $env:MATCHES=$null
```

### Frontend

Run these from the `frontend` folder. Install once:

```powershell
npm install
```

Start the website, then open http://localhost:5173. The game server must be running too:

```powershell
npm run dev
```

Check everything (formatting, linting, types, contract and quick tests):

```powershell
npm run check
```

Play through it in real browsers, which takes about 15 minutes. Needs Chrome and Docker, and starts its own servers:

```powershell
npm run e2e
```

Fix formatting:

```powershell
npm run format
```

Update the message types after the contract file changes:

```powershell
npm run contract
```

Found on the user's Windows computer on 2026-12-17: Python 3.13.5, Node 22.14.0, Docker 29.8.0, Git 2.47.1. Docker Desktop has to be started by hand.

## Session log

Newest first. Keep each entry to about 5 lines.

```
### YYYY-MM-DD-topic
- Did:
- Checked:
- Left to do:
- Next agent should know:
```

### 2026-12-19-more-companies
- Did: ticket 09. The mvideo and blaute packs and their imwong answers. Added "Exact meanings" to doc 08, more impossible twist pairs to doc 10, and a rule about uneven lists to doc 02.
- Checked: every criterion. 21 deliberate bugs were each caught by a test. Whole matches ran real code in Docker at every company.
- Left to do: nothing in this ticket. Nothing is committed yet. The new companies haven't been played in a browser.
- Next agent should know: `random_order` now gets `solve`, because `slots` and `letters` depend on correct answers. Orders are skipped when a forgotten twist makes lists uneven without changing the answer, since only some players' code would crash.
- For ticket 10: creating a match uses a whole processor core, and the briefing is 20 seconds. mvideo took up to 7 seconds and blaute up to 11, so time it on the real server.

### 2026-12-18-sabotage-screens
- Did: ticket 08. The PM's box and standup comments, the imwong button and tab, the imposter's tools in Private notes, the results reveal, and the three themes and logos. Added "Company themes" to doc 11.
- Checked: every criterion. The user approved the themes on 2026-12-19, after asking for the company name beside the logo. At each company, real browsers checked that the layout is the same in every theme, all text has enough contrast, and the victim's screen shows nothing but the changed line.
- Left to do: nothing in this ticket. Nothing is committed yet.
- Next agent should know: colours are variables at the top of `_styles.css`. Any new colour needs a value that works in every theme, and `expectGoodThemes` in `e2e/sabotage.spec.ts` catches faint text. A refusal says what it was `about`, so it shows in the right tab.
- For ticket 09: nothing in the frontend depends on the company's tasks, only its name.

### 2026-12-18-sabotage
- Did: ticket 07. The `imwong` and `pm` modules, the early twist, the secret edit and the moved deadline. Added `LINE_CHANGED` and `secret_edit_tools` to doc 03, and imwong's chat lines to doc 09.
- Checked: every criterion. 28 deliberate bugs: 27 were caught, after closing one gap in the tests. The last one showed a line that did nothing, so it was removed.
- Left to do: nothing in this ticket. Nothing is committed yet.
- For ticket 08: `state_sync` has the PM's last message, imwong's latest answer, `next_twist` and `secret_edit_until`, so a refresh loses nothing. `pm_message`, `ending` and the HR joke can have a line break in them. The secret edit reaches the victim as a normal `task_edit`. The twist message is sent when the next round starts, not during the standup.
- For ticket 09: add each company's imwong templates to `TEMPLATES` in `imwong/_answer.py`, by the twist's `name`. Until then those tasks would crash when someone asks imwong. The PM already has every company's jokes.

### 2026-12-17-play-a-match
- Did: ticket 06. The `editor` module, match state in `client`, and every screen from briefing to results. Updated doc 04 and the frontend README.
- Checked: every criterion. 4 browsers finished a match with real code, voted someone out, repaired their task and passed 20 of 20 orders.
- Left to do: nothing in this ticket. The user approved every screen on 2026-12-18. Nothing is committed yet.
- For ticket 08: the briefing text in `_Briefing.tsx` is a stand-in for the PM's. The PM's box, his ending and the secret edit in the reveal are still missing. Private notes is where the next twist goes.
- Next agent should know: after `/start` the server sends no `state_sync`, so the browser reconnects once to get one. `e2e/quick_server.py` is the real server, but the host may pick very short timers.

### 2026-12-17-finish-a-match
- Did: ticket 05. Every phase, voting, opened tasks, repair, system tests, leaving and cleanup. Updated docs 01 and 03.
- Checked: every criterion. 21 deliberate bugs were each caught by a test. Full matches with 4, 5 and 6 players ran real code in Docker, won and lost.
- Left to do: nothing in this ticket. Nothing is committed yet. No real people have played it.
- For ticket 06: round 1 can end early, so `phase_changed` may repeat a phase with a new `ends_at`. Votes get no reply unless refused. `task` is null once your own task is opened; look in `opened_tasks`. Compare Yjs state vectors by their contents, never as bytes.
- For ticket 07: the secrets test is `check_secrets` in `backend/tests/test_whole_match.py`. Its checks for `"twist` and `"kind"` may need narrowing for `twist_peek`. `ROUND` in `match/_match.py` says which round's rules each phase uses.

### 2026-12-17-code-a-task
- Did: ticket 04. `packs` with Geronimos, the sandbox service and its client, `match` up to standup 1, and the nickname limit of 12. Updated docs 02, 03 and 06.
- Checked: every criterion. 13 deliberate bugs were each caught by a test. Also ran both real servers on a real clock with 6 players, and the 4 browser tests.
- Left to do: nothing in this ticket. Nothing is committed yet.
- Next agent should know: `standup_1` has no timer yet, so a match waits there. `match` never waits: it checks finished work in `move_time_forward`. `backend/tests/perfect_code.py` writes perfect code for any round from the rules alone, and `MatchContent.inputs_for` connects functions for the system tests.
- For ticket 10: Docker containers were tested without gVisor, on Windows only.

### 2026-12-17-design
- Did: ticket 03. Design spec and preview, frontend tools, `client` and `ui` modules, home page and lobby. Updated docs 05, 06, 07 and 11.
- Checked: 48 quick tests, and 4 tests in real Chrome against the real server, including 7 browser profiles and windows from 600 to 1920px wide. The overflow, contract and import checks were each proven to fail when broken on purpose.
- Left to do: nothing in this ticket. The user is committing it themselves.
- Next agent should know: after start, `/game` is only a placeholder for ticket 06. Vite must keep `changeOrigin: false`, or the server refuses every action as coming from another site. ESLint is kept at 9 and TypeScript at 5.9 because the other tools don't support newer ones yet.

### 2026-12-17-lobby
- Did: ticket 02. Rooms, endpoints, WebSocket, scripted players in `backend/tests/scripted_players.py`, and `contract/openapi.json`. Added `WRONG_SITE` and close codes to doc 03.
- Checked: all checks pass. 12 deliberate bugs were each caught. Cookie and two tabs tried in a real browser.
- Left to do: nothing in this ticket. Nothing is committed yet, including ticket 01.
- Next agent should know: after start, the room only shows the `briefing` phase, and ticket 04 takes over from there. Endpoints must be `async def`, because `rooms` relies on running in one thread.
- For ticket 10: limits use the visitor's IP, so Caddy must pass on the real one. Nothing limits the size of a normal request's body yet, so set that in Caddy.

### 2026-12-17-scaffolding
- Did: ticket 01. Folders, module READMEs, config, health check, and one check command.
- Checked: all checks pass, and each was proven to fail when something was broken on purpose.
- Left to do: the first commit, if the user agrees.
- Next agent should know: container limits are in the game server's config and get sent with each sandbox job, because the sandbox can't import the game server.

### 2026-12-17-docs
- Did: wrote all design docs, the implementation plan, 10 tickets and this file. Installed the `mattpocock-skills` plugin for the user. No code.
- Checked: twist values were tested with throwaway scripts, which aren't in the project.
- Left to do: get the user's approval to start, and answers to the open questions.
- Next agent should know: the game hasn't been played by hand yet, so rules may still change.
