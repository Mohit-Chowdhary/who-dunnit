# 03: Create and join a lobby (frontend)

**Type:** Frontend

**Blocked by:** 02, and **UI references from the user**

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- **Every image and note in `docs/ui-references/`**
- `docs/05-screens.md`: pages, home, lobby, themes, UI references
- `docs/03-api-and-events.md`: endpoints and errors

## What to build

**First, write the design spec.** Turn the references into `docs/11-design-spec.md`: layout, spacing, fonts, colours, buttons, panels and movement, for every screen. Include answers to the open UI questions in `state.md`. **Get the user's approval before writing any screen code.**

Then set up the frontend tools and build the home page and lobby. Four people on different browsers can meet in a room and start.

## Modules

`client` and `ui`. See the plan.

## Acceptance criteria

- [ ] The user approved `docs/11-design-spec.md`
- [ ] One command runs formatting, linting, type checks and tests for the frontend, and it passes
- [ ] Message types are generated from the contract file, not typed by hand
- [ ] 6 browser profiles can join one room, and a 7th sees a clear message
- [ ] Players already in a room never see the room code box
- [ ] Only the host can change settings or start, and everyone sees changes live
- [ ] Refreshing returns you to the same place, and your nickname is prefilled
- [ ] Every error from the server shows a helpful message
- [ ] Screens match the references and spec, and the user approved screenshots
- [ ] No emojis, and everything works with a keyboard

## Not in this ticket

- Match screens (ticket 06)
- Company themes (ticket 08)
