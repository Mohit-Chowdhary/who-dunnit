# 01 - Game design

## The idea

The game is called **Who Dunnit**.

Players are interns at a silly company, building one small system together. Each person writes one Python function. One player is the imposter and wants the finished system to fail.

Each match uses one of three companies: Geronimos (pizza), mvideo (chips) or blaute (AI). The project manager (PM) brings new requirements and the occasional joke. See `09-pm-messages.md`.

Requirements start out incomplete, and new rules appear each round. Everyone's code breaks at some point, so failing tests don't prove guilt.

## Setup

- 4-6 players in a private room, joined with a code.
- Exactly 1 imposter, chosen at random and told privately.
- Each player gets one task and keeps it all match.
- The host picks the company, or leaves it on random.
- Each company has 6 tasks. With fewer players, random tasks are dropped and the server uses its own correct version of them.

## Match flow

| Phase | Default length | What happens |
|---|---|---|
| Briefing | 20 sec | The PM introduces the project, and each player privately sees their role |
| Round 1 | 4 min | Code the normal task |
| Standup 1 | 90 sec | See requirements and test scores. No vote. Twist 1 is revealed at the end |
| Round 2 | 4 min | Code twist 1. imwong unlocks halfway through |
| Standup 2 | 150 sec | See everyone's code, then vote. Twist 2 is revealed at the end |
| Round 3 | 4 min | Code twist 2. The imposter can use their secret edit |
| Final standup | 90 sec | See the latest scores and code, then take the final vote |
| Repair | 3 min | Fix opened tasks together |
| System tests | Automatic | Everyone's code runs together and decides the winner |

With these defaults, a full match takes about 21 minutes. The server controls every timer. When a round ends, editing locks and the server tests the last saved code.

## Lobby settings

The host can change these before starting. Everyone in the lobby can see them, and they lock when the match starts.

- Length of each round, each standup and repair, set separately
- Company: Geronimos, mvideo, blaute or random

The allowed ranges are **not decided yet**. We'll choose them after playtesting. An early final vote uses the final standup's length.

### Deadline moved closer

After good results, the PM may say they've moved the deadline closer. The **next round then gets only 75% of its normal time**. At the final standup, it shortens repair instead. If repair is skipped, nothing happens. Anything that starts or ends "halfway" uses the shorter time.

## Tests during a round

- Players see 2 tests and can run them whenever they like.
- Code saves automatically. Refreshing or reopening the tab brings it back.
- All 10 tests run when the round ends, and standup shows the score, such as "4/10".
- In round 1 the screen doesn't mention hidden tests, so the first standup is a surprise.

See `02-task-packs.md` for how tests are built.

## Standups

- Everyone is already in a Discord voice call, so all discussion happens there. There is no typing or in-game chat.
- Standup 2 is the longest because it's the first time people see each other's code.
- The PM sometimes comments on the team's results, but not every time.
- There is no edit history.

## Voting

- Each active player has one vote, or can skip. They can change it until the standup ends.
- The player with the most votes is out. If there's a tie, or "skip" has the most votes, nobody is out.
- Only votes that were cast count. Someone who does nothing isn't skipping.
- You can't vote for yourself. If a player is removed, votes by them and for them are dropped.
- The game doesn't say whether a voted-out player was the imposter until the results screen. The match continues either way, so nobody knows if they got the right person.
- Voted-out players can watch, but can't edit or vote.
- Their task becomes an **opened task**.

## Opened tasks

A task opens when its owner is voted out or removed for disconnecting. All active players can then edit it together with live cursors, during rounds and repair.

All other code stays private while it's being typed. Others only see the read-only copy shown at standup 2 and the final standup.

In repair, **only opened tasks can be edited**. This stops an uncaught imposter from breaking their own code at the last second. If no tasks are open, repair is skipped.

## The imposter

- Sees the next twist for their own task one round early. Using it too soon makes them look suspicious.
- Gets **one secret edit** in round 3: replace one line, up to 80 characters, in another active player's private code.
- Must use it in the first half of round 3, so the victim has time to notice.
- The victim gets no alert.
- Loses the secret edit if voted out earlier.

## Winning

After repair, the system tests run 20 orders through everyone's connected code. See "System tests" in `02-task-packs.md`.

- **16 or more pass (80%):** civilians win.
- **Fewer than 16 pass:** the imposter wins, even if they were voted out. The results screen says **"Imposters win"**.

Either way, the PM sends a funny ending that matches the company.

Voting out the imposter doesn't win the match by itself. It stops them doing more damage and lets the team fix their task.

## Disconnects

There is no Leave button during a match. If someone closes the tab:

1. Others see "Reconnecting..." for 2 minutes. The match continues and their last saved code still counts.
2. If they return in time, they carry on as normal.
3. If not, they are removed and their task opens.

Then check these in order:

| Situation | Result |
|---|---|
| The imposter was removed | Civilians win |
| 2 or fewer active players remain | Imposter wins |
| 3 remain in the briefing, round 1 or standup 1 | Go straight to an early final vote |
| Otherwise | Keep playing |

- In an **early final vote**, the vote decides the winner because the code isn't finished. If the imposter isn't voted out, they win.
- If this happens during round 1, the round ends at once and the code is scored before the vote. Otherwise round 1 runs its full time.
- Voted-out players don't count as active, so nothing changes if they leave.
- These checks stop once the final vote ends. After that, only the system tests matter.
- Nobody is removed after the final vote, so someone who leaves during repair keeps their place and can come back for the results.

## imwong

A very confident chatbot that writes code which looks right and usually isn't.

- Its "stuck?? try me" button appears halfway through round 2 and stays until repair ends.
- Anyone can use it, including the imposter.
- Each player gets one answer in round 2, one in round 3 and one in repair.

See `02-task-packs.md` for how its answers work.

## Not in version 1

Accounts, public matchmaking, other programming languages, task rotation, edit history, match history.

## To decide after playtesting

- The allowed ranges for lobby timers.
- Longer rounds and standups. Functions now connect and take more explaining, so the default times may be too short.
