# 08: Sabotage, imwong, PM and themes (frontend)

**Type:** Frontend

**Blocked by:** 06, 07

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- **Every image and note in `docs/ui-references/`**
- `docs/11-design-spec.md`
- `docs/05-screens.md`: coding, themes
- `docs/01-game-design.md`: the imposter, imwong
- `docs/09-pm-messages.md`: when messages appear

## What to build

Players can see and use everything from ticket 07: the imposter's tools, the winking imwong button and chat, PM messages and callouts. The game also takes on the look of the chosen company.

## Modules

`ui`, with small additions to `client`.

## Acceptance criteria

- [ ] The imposter can see their next twist and make the secret edit, and the victim sees no alert
- [ ] Someone glancing at the screen can't easily tell who the imposter is, following the approved design spec
- [ ] The imwong button appears at the right time, and its code can be copied
- [ ] PM callouts never cover the editor or steal typing focus
- [ ] All three company themes use the exact colours in doc 05, and switching company never changes the layout
- [ ] Text is readable in every theme
- [ ] The user approved screenshots of each theme against the references
- [ ] No emojis

## Not in this ticket

- The tasks for mvideo and blaute (ticket 09)
