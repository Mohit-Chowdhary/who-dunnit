# 11 - Design spec

**Status: approved by the user on 2026-12-17.**

How the website looks. What each screen contains is in `05-screens.md`. To see it, open `design-preview.html` in a browser. The preview is only a drawing, and its code shouldn't be reused.

## The idea

A cheerful old computer program: thick black lines, flat bright colours and pixel lettering. It should feel like a toy, not like a coding test.

**Simple comes first.** Each screen has one obvious main button, and nothing is decorated if that makes it harder to read.

| Reference | What we take |
|---|---|
| Serendipity Arts | Windows with title bars, thick black outlines, green background, blue, red and yellow |
| "Custom software" | Tall pixel lettering for titles |
| straw.page | Big title and one loud block in the middle of the home page |
| `icons/imwong.png` | imwong's face |

## Fonts

| Use | Font | If it's missing |
|---|---|---|
| Titles | Tall pixel serif lettering, see below | |
| Buttons, labels, title bars, timers | Silkscreen, which only has capitals. Room codes use it too, because every letter and number is easy to tell apart | monospace |
| **Code**, requirements, PM messages and other reading text | **Comic Sans MS** | Comic Neue |

- Comic Sans comes with Windows and Mac. Comic Neue is free and similar, for everyone else.
- Host the font files ourselves.
- **Titles** are drawn small from a free serif font, narrowed, turned into pure black pixels, then enlarged without smoothing. They shrink to fit narrow windows. Screen readers must still get real text.
- **Code** is 17px with a line height of 1.5. Comic Sans has very narrow spaces, so widen them with `word-spacing: 0.25em`. Otherwise Python's indentation is hard to see.
- Reading text is at least 16px, and labels at least 14px.

## Colours

These are for the home page and lobby. During a match, company colours from `05-screens.md` replace the background, title bars and main button.

| Use | Colour | Text on it |
|---|---|---|
| Background | Green `#54FC81` | Black |
| Title bars | Blue `#5454FF` | White |
| Main button, highlights | Yellow `#FFE94A` | Black |
| Warnings, last seconds | Red `#FC5453` | Black |
| Windows | White `#FFFFFF` | Black |
| Lines | Black `#000000` | White |

### Company themes

The colours come from "Themes" in `05-screens.md`. This is where each one goes. Anything not listed stays as above. Themes may only change colours, never sizes or spacing.

| | Geronimos | mvideo | blaute |
|---|---|---|---|
| Background | Blue | `#1A1A1A` | Parchment |
| Windows | White | Cards | White |
| Title bars | Red, with a black label | Black, with a green label | Parchment, with an orange label |
| Chosen tab | Black | Green | Orange |
| Main button | Blue | Green | Orange |
| New rules, your vote, PM messages | Yellow | Green | Orange |
| Lines | Black | Borders | Stone grey |

- mvideo and blaute use their one bright colour sparingly, so the main button stands out from the bar it sits on.
- Text on blaute's orange is black, because white is too faint at these sizes.
- blaute's round timer is parchment, because orange looks too much like the red of the last seconds.
- Warnings, "Passed" and "Failed" keep the same colours in every theme.
- Each logo is a 42px square at the left of the top bar, with the company's name beside it. Below 1000px wide, only the logo shows.

**The code editor is always dark**, in every theme, so it looks like a real coding screen. Everything around it stays light.

| In the editor | Colour |
|---|---|
| Background | Black `#000000` |
| Normal text, cursor | White `#FFFFFF` |
| Current line | `#222222` |
| Line numbers, comments | Grey `#9AA0A6` |
| Keywords, such as `def` and `return` | Pink `#FF8AD8` |
| Function names | Light blue `#5CD6FF` |
| Numbers | Orange `#FF9F1C` |
| Text in quotes | Green `#54FC81` |

The same colours are used wherever code is shown, such as standups.

## Shapes and spacing

- **Lines:** 3px solid black around windows, buttons and boxes.
- **Corners:** square, except buttons, which have 12px round corners.
- **No** soft shadows, gradients or see-through panels.
- **Spacing:** steps of 8px. 16px inside windows, and 16px between them.
- **Windows:** a title bar with a black label in it. Windows can't be dragged or closed, so there are no fake buttons.
- **Scrollbars:** thick and blocky, like the reference.

## Narrow windows

Nothing may spill out of its box or make the page scroll sideways, down to 600px wide. The preview gets this wrong in the lobby.

- Below 1000px, the lobby's two windows stack instead of squeezing.
- Let boxes shrink and wrap before anything overflows. Long names are cut with "...".
- Below 600px, show the "please use a computer" message from doc 05.

## Buttons

- White by default. Yellow for the one main action on a screen.
- **Hover:** underlined. **Pressed:** black with white text. **Keyboard focus:** a 3px blue outline with a gap.
- **Turned off:** grey, with the reason written beside it, such as "Waiting for 1 more player".

## Pictures

- 16x16 pixels, enlarged without smoothing, with a 3px black outline.
- The 12 pictures are in `frontend/src/ui/_pictures.json`. Each is 256 characters, row by row from the top left, and each character is a colour:

| | Colour | | Colour | | Colour |
|---|---|---|---|---|---|
| `0` | Black `#000000` | `4` | Orange `#FF9F1C` | `8` | Light blue `#5CD6FF` |
| `1` | White `#FFFFFF` | `5` | Yellow `#FFE94A` | `9` | Blue `#5454FF` |
| `2` | Grey `#9AA0A6` | `6` | Green `#54FC81` | `a` | Pink `#FF8AD8` |
| `3` | Red `#FC5453` | `7` | Dark green `#1E8C4A` | `b` | Brown `#8A5A33` |

**Who gets which:** start from a number made from the room code, then add the number in the `player_id`. If someone who joined earlier already has that picture, take the next free one. This gives every browser the same answer, and different rooms get different pictures.

## Movement

- Short and blocky: up to 200ms, in a few steps instead of smoothly.
- Only movement with a purpose: a PM message arriving, imwong winking, the last seconds of a timer, and results appearing.
- Turn it all off for people whose computer asks for reduced motion.

## Screens

### Home
The title, large, with one window below it: name box, "Create a room", then the room code box and "Join". Names are 1 to 12 characters, with a small counter.

The top of "How to play" peeks in at the bottom of the window, so people know to scroll. Its five steps are numbered cards in a row, wrapping on narrow windows, with the rest in plain text.

### Lobby
Two windows. **Left:** the room code, very large, with Copy, then 6 seats with pictures and names. Empty seats have a dashed outline. **Right:** company and timers, then Start. Company is a dropdown. Each timer is a blocky slider in 5-second steps, with its time beside it. The time changes as you drag, and everyone else sees it when you let go. For everyone else, the settings are plain text and Start is replaced by "Waiting for the host". Leave is in the top bar, far from Start. "How to play" is below both windows, and looks the same as on the home page.

### Briefing
The PM's message in one window, and the private role card in another.

### Coding
Two columns, like LeetCode. The left is about a third of the width.

```
+--------------------------------------------------+
| Round 2      [pictures and names]        02:41   |
+----------------+---------------------------------+
| What to build  | order_cost.py           Saved   |
| 1. ...         |                                 |
| 2. ... NEW     |   code, in Comic Sans           |
|                |                                 |
+----------------+---------------------------------+
| From the PM    | Tests | Private notes | imwong  |
| message        | results                  [Run]  |
+----------------+---------------------------------+
```

- **The PM's box is always there**, even when empty, and has room for the longest message. Messages never cover or move the code. A new one flashes the box twice, then stays until the next one. A passing joke shows there for 12 seconds, then the last message comes back.
- **imwong's button** appears between the tabs and Run, so nothing else moves. One click asks about the open task and opens the imwong tab.
- **The imposter's tools** are at the top of Private notes, in plain text and small controls. Until that tab is opened, the imposter's screen is exactly the same as anyone else's. For the secret edit, choosing a line turns it into a text box in place.
- If the requirements get long, their own box scrolls.
- Line numbers are down the left of the code, and the current line is highlighted.
- On a 1366x768 laptop, the editor shows at least 12 lines and the page itself never scrolls.

### Standups and voting
- **A huge timer** across the top: numbers at least 72px tall, and a bar that empties. In the last 10 seconds it turns red and says "Last chance to vote".
- One large card per player with their picture, name, score and a Vote button, plus a Skip card of the same size.
- Your choice gets a thick yellow frame and the words "Your vote". You can change it until time is up.
- Standup 1 looks the same, without vote buttons.
- If the PM has a comment, it's a coloured strip under the timer.
- Where code is shown, clicking a card opens that player's code below.

### Results
Orders appear one at a time as "Passed" or "Failed", with an icon. Then one window with the winner in large title lettering and the PM's ending, followed by the reveal.

### Messages and errors
Errors appear beside whatever caused them, in plain words, with a red bar and an icon. Reconnecting shows a bar across the top.

## Answers to the open questions

- **Fake office computer?** Only lightly. It looks like an old computer program, but there's no desktop, icons or draggable windows, which would get in the way.
- **Private notes for everyone?** Yes, as a tab beside the tests. Civilians see their role and a reminder of what to do. The imposter sees their next twist there, and the secret edit in round 3. The tab looks the same for everyone, so it doesn't give anyone away.
