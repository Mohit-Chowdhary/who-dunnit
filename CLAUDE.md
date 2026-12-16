# Who Dunnit

A browser game for 4-6 players. Everyone codes a small Python function, one player is the imposter, and the requirements keep changing.

## Start here

**Read `state.md` first, every session.** It says what's done, what's being worked on, what's next and whether coding is allowed yet. Update it as you work, following its instructions.

## Rules for agents

- Don't write game code until `state.md` says coding is allowed. Only the user can allow it.
- Claim a ticket in `state.md` before starting it, and do only that ticket.
- Read everything in the ticket's "Read first" list.
- Never put frontend and backend work in the same ticket.
- Build few, deep modules with small interfaces, as listed in `docs/07-implementation-plan.md`.
- For any frontend work, always use the images in `docs/ui-references/` and `docs/11-design-spec.md`. If they're missing, stop and ask.
- If a request conflicts with a doc, say so and update the doc first.
- Each rule lives in one doc only. Link to it instead of copying it.
- The user edits the docs directly, sometimes with notes inside them. Reread a doc before changing it, and never overwrite their edits.
- Don't mark a ticket DONE until every acceptance criterion has been checked.
- Ask the user before committing, pushing or deploying.

## Fixed decisions

- Backend: FastAPI, one process.
- Players write Python only.
- No accounts, database or Redis. Live rooms stay in server memory.
- Never run player code inside the FastAPI process.
- Never send a player something they shouldn't know, even if the screen hides it. See the visibility table in `docs/04-game-state.md`.
- **No emojis anywhere on the website.** Use SVG icons or words.

## Docs

| File | Covers |
|---|---|
| `state.md` | Progress, ticket board, decisions, open questions |
| `docs/01-game-design.md` | Rounds, voting, disconnects, winning |
| `docs/02-task-packs.md` | Shared task rules, Geronimos pizza pack, tests, scoring, imwong |
| `docs/03-api-and-events.md` | Endpoints and WebSocket messages |
| `docs/04-game-state.md` | What the server remembers, and who can see it |
| `docs/05-screens.md` | Pages, what they show, and company colours |
| `docs/06-security-hosting.md` | Sandbox, limits, deployment |
| `docs/07-implementation-plan.md` | Tools, structure, modules, code rules, ticket order |
| `docs/tickets/` | The 10 tickets, with blockers and acceptance criteria |
| `docs/08-more-packs.md` | mvideo and blaute packs |
| `docs/09-pm-messages.md` | PM jokes, briefings and endings |
| `docs/10-twist-values.md` | Tested numbers for every twist |
| `docs/11-design-spec.md` | Visual design. Written in ticket 03 |
| `docs/design-preview.html` | Clickable drawing of the design. Not part of the game |
| `docs/ui-references/` | The user's UI references |
