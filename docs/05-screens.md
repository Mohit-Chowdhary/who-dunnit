# 05 - Screens

## Pages

| Page | Who sees it |
|---|---|
| `/` | Players who aren't in a room |
| `/lobby` | Players in a room that hasn't started |
| `/game` | Players in a match |

Each page checks `GET /me` first and redirects you to the right one. If you're already in a room, you never see the room code box.

## Home
- The game's name, Who Dunnit, also used as the page title
- Nickname, prefilled from last time
- Create room button
- Room code box and Join button
- "How to play", further down the page

## Lobby
- Room code with a copy button
- Player list with pictures, showing the host
- Time left before the room expires
- Settings: timer lengths and company. The host can edit them, everyone else can only view them
- Leave button
- Start button, for the host only, turned off until 4 players are connected
- "How to play", below everything else, to read while waiting

## How to play
The same text on the home page and in the lobby:

> You're all interns at a silly company, building one small system together. One of you is the imposter, and wants it to fail.
>
> 1. **Code.** Everyone writes one small Python function. You only have a few minutes.
> 2. **Talk.** After each round there's a standup. See how everyone did, and discuss it on your Discord call.
> 3. **Vote.** From the second standup on, you can vote someone out. Choose carefully, because the game won't say if you were right.
> 4. **Repeat.** There are three rounds. The PM promises the requirements are final.
> 5. **Ship it.** At the end, everyone's code runs together. If enough of it works, the team wins. If not, the imposter wins, even if they were voted out.
>
> **Before you start:** you need 4 to 6 players, a computer each and a Discord call. Don't share your screen. If your tab closes, you have 2 minutes to come back.

**Never reveal here:**
- That imwong's answers are usually wrong
- The imposter's secret edit in round 3, or that they see their next twist early
- That there are hidden tests

## Player pictures
Every player gets one of the 12 pictures in `frontend/src/ui/_pictures.json`, and no two players in a room have the same one. Players can't choose or change it. Pictures appear beside names everywhere: lobby, coding, standups, votes and results.

The browser picks them without the server's help, and everyone sees the same ones. How it picks is in `11-design-spec.md`.

## Briefing
The PM's welcome message, shown to everyone, with a private card showing your role. Remind players not to share their screen.

## Coding
Split in two like LeetCode: reading on the left, code on the right.

- **Top:** round, players with statuses, and timer
- **Left, top:** all requirements so far, with the newest one highlighted
- **Left, bottom:** the PM's own space. It's always there, so a PM message never covers or moves the code
- **Right, top:** code editor in Comic Sans, with a small "Saving" or "Saved" label
- **Right, bottom:** 2 visible tests, Run button, results and printed output
- **imwong:** the button winks and says "stuck?? try me" once unlocked. Its answer appears in a tab beside the tests, with a Copy button
- **Opened tasks:** extra editor tabs with everyone's named cursors

Only the imposter also sees:
- Their next twist
- In round 3, a secret edit panel: choose a player, choose a line, type the replacement
- Time left to use it

## Standup

| | Standup 1 | Standup 2 | Final standup |
|---|---|---|---|
| Requirements | Yes | Yes | Yes |
| Scores | Yes | Yes | Yes |
| PM comment | Sometimes | Sometimes | Sometimes |
| Code | No | Yes | Yes |
| Vote | No | Yes | Yes |

At the end of standups 1 and 2, the new twist appears as a client message.

**Voting** has a large timer that can't be missed, and shows each player's picture and name.

## Early final vote
The standup 1 information, a vote, and a PM message explaining that too many players left.

## Voted out
A clear "You're out" message, then a view-only version of what all active players can see. No roles or private code.

## Repair
Tabs for every opened task, with live cursors, visible tests and imwong.

## Results
1. The 20 orders appear one by one as passed or failed.
2. The winner is shown, with the PM's ending.
3. The imposter, their secret edit and all twists are revealed.
4. A Leave button returns to the home page.

## Reconnecting
- **Others see** "Reconnecting..." and a countdown beside the player's name.
- **The player** returns to the same phase with their saved code.
- **If removed,** they see a message and a button back to the home page. This happens after 2 minutes.

## Themes

The layout is the same for every company. Only colours, logo and jokes change. The home page and lobby use a neutral theme until a company is chosen.

### Geronimos
Logo: a pizza slice.

| Use | Colour |
|---|---|
| Primary | Blue `#006491` (alternative `#0B648F`) |
| Secondary | Red `#E31837` (alternative `#E21737`) |
| Base | White `#FFFFFF` |

White text is readable on both the blue and the red.

### mvideo
Logo: a simple chip. Dark theme.

| Use | Colour |
|---|---|
| Accent, highlights, main buttons | Green `#76B900` |
| Logo base | Black `#000000` |
| Background | `#1A1A1A` |
| Cards | `#262626` |
| Borders | `#3C3C3C` |
| Main text | `#FFFFFF` |
| Secondary text | `#B3B3B3` |
| Muted text | `#7A7A7A`, large or unimportant text only |

Use **black** text on green. White on this green is too hard to read.

### blaute
Logo: a white flower.

| Use | Colour |
|---|---|
| Accent, highlights, main buttons | Rust orange `#C15F3C` |
| Background | Parchment `#F4F3EE` |
| Cards | White `#FFFFFF` |
| Borders and quiet details | Stone grey `#B1ADA1` |

The grey is too faint for text people need to read, so use a darker grey for small labels. On orange, keep white text large or bold.

### Rules for all themes
- **No emojis anywhere on the website**, including PM messages, buttons, results and the page title. Use simple SVG icons or words.
- Draw our own logos. Don't copy a real company's logo.
- Show test results with an icon and the word "Passed" or "Failed", not colour alone, because green, red and orange are also theme colours.

## UI references

The user will provide these in `docs/ui-references/`. Every frontend ticket must use them and `11-design-spec.md`, which ticket 03 writes from them. No frontend work starts without the references.

## Size
Designed for laptops. On a phone, show a message asking the player to use a computer.
