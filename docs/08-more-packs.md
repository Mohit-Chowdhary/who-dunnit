# 08 - More packs

These follow all the shared rules in `02-task-packs.md`. **X** and **Y** are random numbers, letters or names.

All six functions connect and end in **one final answer**. See "System tests" in `02-task-packs.md`.

## mvideo

Turn a pile of rocks into graphics cards.

### How it connects

| Function | Gets from other players | Gets from the order |
|---|---|---|
| `gather_silicon` | | `rocks` |
| `melt` | good rocks | |
| `cut_shape` | wafers | `blade` |
| `fit_into_gpu` | chips | `slots` |
| `cool_gpu` | fitted chips, wafers | |
| `price_gpu` | fitted chips, fans | |

The final answer is the **price**. The order has one slot for each chip that correct code would make.

### Tasks

| Task | Normal rule | Trivial tests |
|---|---|---|
| `gather_silicon(rocks)` | Each number is a rock's silicon %. Keep rocks with 50 or more | [80, 10] → [80], [75, 30] → [75] |
| `melt(rocks)` | Turn each rock into a wafer. Size is the % divided by 10, ignoring the remainder | [50] → [5], [50, 60] → [5, 6] |
| `cut_shape(wafers, blade)` | Each chip's size is the remainder of wafer ÷ blade | ([7, 8], 5) → [2, 3], ([5], 3) → [2] |
| `fit_into_gpu(chips, slots)` | Count positions where the chip is exactly the same size as its slot. Both lists are the same length | ([2, 3], [2, 3]) → 2, ([1], [4]) → 0 |
| `cool_gpu(fitted, wafers)` | 1 fan per fitted chip, plus 1 per full 10 of total wafer size | (1, [5]) → 1, (2, [6, 6]) → 3 |
| `price_gpu(fitted, fans)` | $100 per fitted chip + $20 per fan | (1, 1) → 120, (2, 3) → 260 |

### Twists

| Task | Possible twists |
|---|---|
| `gather_silicon` | The minimum is now X; rocks of X or more are fake; multiples of X are cursed, so drop them; the truck only carries the first X good rocks |
| `melt` | Rocks of X or more come out 1 size bigger; odd percentages come out 1 smaller; multiples of X are brittle and come out 1 smaller |
| `cut_shape` | Chips of size 0 become the blade's size; blade X is blunt and cuts like X + 1; leftovers of exactly X are polished up by 1 |
| `fit_into_gpu` | Chips within X of the slot size also fit; chips of size X fit anywhere; slots of X or bigger only fit chips exactly 1 smaller; slots of size X are broken |
| `cool_gpu` | A total wafer size of X or more needs 2 extra fans; every wafer of size X needs its own extra fan; if nothing fits, use no fans |
| `price_gpu` | If nothing fits, sell it as a paperweight for $X; X or more fitted chips double the price; more than X fans adds a $30 power tax; an even number of fans adds $15 for RGB lights |

### Exact meanings

- **Remainders in `cut_shape` twists** always use the blade given, even when that blade is blunt.
- **An even number of fans** includes 0.
- **No fans if nothing fits** removes the fans counted so far, so a newer twist can still add some.

### Example order

Rocks [62, 34, 91], blade 4, slots [2, 3]:

| Step | Result |
|---|---|
| `gather_silicon` | [62, 91] |
| `melt` | [6, 9] |
| `cut_shape` | [2, 1] |
| `fit_into_gpu` | 1 |
| `cool_gpu` | 2 |
| `price_gpu` | **$140** |

## blaute

Hire engineers, burn money, train an AI, go public. All names and letters are lowercase.

### How it connects

| Function | Gets from other players | Gets from the order |
|---|---|---|
| `poach_closeai_engineers` | | `names`, `smartness` |
| `burn_money` | hired engineers | |
| `machine_learn` | hired engineers, money | `letters`, `cutoff` |
| `hype_level` | score | `tweet` |
| `solve_p_np` | money | `target` |
| `launch_ipo` | hype, money, solutions | |

The final answer is the **share price**. The order has one letter for each engineer that correct code would hire.

### Tasks

| Task | Normal rule | Trivial tests |
|---|---|---|
| `poach_closeai_engineers(names, smartness)` | Return the names of engineers with smartness 100 or more | (["ed", "kim"], [140, 60]) → ["ed"], (["jo"], [90]) → [] |
| `burn_money(team)` | Engineers charge $10 per letter of their name. Return a list with each one's cost | ["ed"] → [20], ["jo", "kim"] → [20, 30] |
| `machine_learn(letters, words, money, cutoff)` | Count every index `i` where `letters[i] == words[i][0]`, but only if `money[i] <= cutoff` | (["e", "k"], ["ed", "kim"], [20, 30], 50) → 2, (["e", "k"], ["ed", "kim"], [20, 90], 50) → 1 |
| `hype_level(score, tweet)` | 20 × score, plus 5 for every "!" | (1, "hi") → 20, (2, "wow!") → 45 |
| `solve_p_np(money, target)` | Count the pairs of payments that add up to the target. Each pair counts once | ([10, 90, 40], 50) → 1, ([10, 90, 40], 200) → 0 |
| `launch_ipo(hype, money, solutions)` | $500 + hype − total money + $50 per solution, never below 0 | (20, [10], 0) → 510, (40, [20, 30], 1) → 540 |

**`machine_learn` inputs:** `letters`, `words` and `money` are lists of the same length, and `cutoff` is one number. Four inputs is fine here, because index `i` means the same engineer in all three lists.

**The `solve_p_np` joke:** finding any group of numbers that hits a target is a famous NP problem. We only check pairs, which is easy, so the PM is sure that P = NP.

### Twists

| Task | Possible twists |
|---|---|
| `poach_closeai_engineers` | The minimum is now X; engineers of X or more leave to start their own company; names starting with X are our spies and always get in; only the first X hires get a desk |
| `burn_money` | Names of X or more letters demand $20 extra; every Xth engineer also gets a $50 yacht payment; names ending in X work for free |
| `machine_learn` | Words containing the letter X or more times don't count, even if they start with it; words ending in the letter also count; the letter X matches anything; matches on words of X or more letters count double |
| `hype_level` | Tweets containing "AGI" get 30 extra; more than X "!" looks desperate and loses 10; a score of X or more gets 25 extra |
| `solve_p_np` | Pairs within $10 of the target also count; payments next to each other can't pair; a payment can also pair with itself; groups of three also count; payments of exactly $X are cursed and can't be used |
| `launch_ipo` | Hype of X or more adds $25 of FOMO; spending more than $X in total causes a $30 panic; X or more solutions add $100; any single payment over $X leaks to the press and costs $40; the price can't go above $X |

`machine_learn` twists **only ever change the letters and words rules**. The `money[i] <= cutoff` check stays the same all match.

### Exact meanings

- **A new minimum** doesn't bring back engineers who left for being too smart.
- **Every Xth engineer** counts from 1, so every 3rd means places 3, 6 and so on.
- **Counting double** in `machine_learn` applies to every match, whichever rule made it match.
- **Within $10** applies to every total, including groups of three and a payment paired with itself.
- **Neighbours can't pair** only affects pairs, not groups of three.
- **A payment over $X** costs $40 once, however many there are.
- **The highest price** applies after every other rule.

### Example order

Names [ana, bob, kim, jo], smartness [140, 60, 120, 110], letters [a, k, x], cutoff 30, tweet "AGI soon!", target 50:

| Step | Result |
|---|---|
| `poach_closeai_engineers` | [ana, kim, jo] |
| `burn_money` | [30, 30, 20] |
| `machine_learn` | 2 |
| `hype_level` | 45 |
| `solve_p_np` | 2 |
| `launch_ipo` | 500 + 45 − 80 + 100 = **$565** |

If `burn_money` wrongly returned 40 for ana and kim, they'd be over the cutoff. The AI would learn nothing, hype would drop, and it would look like `machine_learn` was broken.

### Example `machine_learn` twist

"Words with the letter 3 or more times don't count", with letters [a, a, b], words [ana, amanda, bob] and everyone under the cutoff:

- `ana` counts: it starts with "a" and has only two.
- `amanda` doesn't count: it has three.
- `bob` counts.

The answer is now 2 instead of 3.

Use some names with repeated letters, such as amanda, ariana, bobby and lillian, so this twist has enough tests.
