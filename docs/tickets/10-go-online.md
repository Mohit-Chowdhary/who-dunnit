# 10: Put it online

**Type:** Hosting. Server setup only

**Blocked by:** 08, 09, and **servers and a domain chosen by the user**

## Read first

- `state.md`, then `CLAUDE.md`
- `docs/07-implementation-plan.md`: modules, code rules and testing
- `docs/06-security-hosting.md`

## What to build

Friends can play at a real web address, with player code running on its own separate server. Ask the user before buying anything, going live or inviting people.

## Modules

Only the `deploy` folder. Bugs found in the game go in `state.md` under known problems.

## Acceptance criteria

- [ ] A full match with each company works over HTTPS on the real address
- [ ] The sandbox server can't be reached from the internet, and all attack tests from ticket 04 pass there
- [ ] Direct requests that skip Cloudflare are refused
- [ ] 10 matches ending a round together all get scores. The time is recorded
- [ ] No secrets are in the repo or logs
- [ ] Steps to deploy, undo a deploy and check health are written down
- [ ] The user approved going live

## Not in this ticket

- New features
