# 01: Project scaffolding

**Type:** Setup. No features

**Blocked by:** The user says coding can start

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/06-security-hosting.md`: limits
- `docs/01-game-design.md`: default timers

## What to build

A clean project that every later ticket builds on. A new agent can clone it, run one command to check everything, and see where each kind of code belongs.

This sets up the repo, backend and sandbox tools. `frontend/` only gets a README describing its structure, because ticket 03 installs the frontend tools. That keeps frontend and backend work apart.

## Modules

Create the folders and empty public interfaces from the plan. Add no game behaviour.

## Acceptance criteria

- [x] The folder structure matches the plan, and each module has a short README with its purpose and interface
- [x] One command runs formatting, linting, type checks and tests for the backend and sandbox, and it passes
- [x] An automatic check fails if a module imports another module's private files
- [x] All timers and limits from the docs are in one config file, with temporary lobby ranges marked as undecided
- [x] The app starts and a health check responds
- [x] `.gitignore` covers secrets, dependencies and build files
- [x] Install, run and check commands are written in `state.md`
- [ ] The user was asked before the first commit

## Not in this ticket

- Rooms, matches or any screen
- Frontend packages (ticket 03)
