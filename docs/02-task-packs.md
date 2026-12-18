# 02 - Task packs

A task pack is one company's small system, split into 6 functions. This doc has the shared rules and the Geronimos pizza pack. The mvideo and blaute packs are in `08-more-packs.md`.

## Rules for every task

- Inputs and outputs are whole numbers, text, True/False, or lists of numbers or text. No decimals or rounding.
- If correct code returns `40.0` instead of `40`, count it as correct. Nobody should fail because they used `/` instead of `//`.
- The normal rule should be easy. The difficulty comes from twists.
- Each function can be tested without anyone else's code.

## The six Geronimos tasks

An order has `text` (how many pizzas), an `item_id`, `toppings`, `allergies`, a distance in `km` and a coupon `code`.

### How it connects

| Function | Gets from other players | Gets from the order |
|---|---|---|
| `read_quantity` | | `text` |
| `order_cost` | quantity | `item_id` |
| `check_toppings` | | `toppings`, `allergies` |
| `bake_time` | quantity, toppings | |
| `deliver` | baking time | `km` |
| `final_bill` | cost, minutes | `code` |

The final answer is the **bill**.

### Tasks

| Task | Normal rule | Trivial tests |
|---|---|---|
| `read_quantity(text)` | Turn "1" to "20", "one" to "ten", "dozen", "a dozen" or "2 dozen" into a number | "3" → 3, "5" → 5 |
| `order_cost(item_id, qty)` | Menu price × quantity | (11, 1) → 10, (11, 2) → 20 |
| `check_toppings(toppings, allergies)` | Return the toppings that aren't in the allergies list, in the same order | (["ham", "corn"], ["corn"]) → ["ham"], (["basil"], []) → ["basil"] |
| `bake_time(qty, toppings)` | 10 minutes + 2 per pizza + 3 per topping | (1, ["ham"]) → 15, (2, ["ham", "corn"]) → 20 |
| `deliver(km, baking)` | Total minutes: baking time + 3 per km | (2, 15) → 21, (4, 20) → 32 |
| `final_bill(cost, code, minutes)` | Subtract the coupon, then $1 for every minute over 30 as an apology. Never below 0. Unknown codes do nothing | (50, "SAVE5", 20) → 45, (30, "", 30) → 30 |

**Menu:** 11: $10, 12: $30, 14: $20, 15: $14, 17: $16, 22: $18, 24: $12, 25: $50, 27: $24

**Coupons:** SAVE5: $5, PIZZA10: $10, BIG20: $20

**Toppings:** ham, corn, basil, olives, garlic, cheese, spinach, mushroom, jalapeno, pineapple, pepperoni, anchovies

Prices are even so that 50% off is a whole number.

### Example order

"a dozen" of item 14, toppings [ham, corn, garlic], allergic to [corn], 4 km away, code PIZZA10:

| Step | Result |
|---|---|
| `read_quantity` | 12 |
| `order_cost` | 240 |
| `check_toppings` | [ham, garlic] |
| `bake_time` | 40 |
| `deliver` | 52 |
| `final_bill` | 240 − 10 − 22 = **$208** |

## Twists

Each task gets 2 random twists per match, chosen once at the start. **X** and **Y** are random numbers.

| Task | Possible twists |
|---|---|
| `read_quantity` | A dozen means X; number words give one extra; digits of X or more give one extra |
| `order_cost` | Item IDs ending in X are 50% off; quantity X is charged double; one item is free when quantity is a multiple of X; even item IDs cost $Y extra; a third off when the menu total is divisible by X |
| `check_toppings` | Topping X is out of stock; names of X or more letters don't fit on the label, so drop them; X or more allergies means a plain pizza with no toppings; only the first X toppings fit |
| `bake_time` | Multiples of X pizzas take 5 minutes longer; more than X pizzas needs a second oven, adding 4 minutes; topping X burns and adds 6 minutes; X or more toppings add 8 minutes |
| `deliver` | Distances ending in X have a shortcut, so travel takes no time; more than X km runs out of fuel and adds 10 minutes; if baking takes more than X minutes, the driver naps for 7; multiples of X km hit red lights and add 5 minutes |
| `final_bill` | Codes starting with X count double; code X has expired; costs of $X or more get $7 off; the apology only starts after X minutes; the bill can't go below $5 |

Each twist must affect at least 3 different inputs, because it needs 3 tests. That rules out twists like "exactly 7 km is free".

No twist is guaranteed to appear. "Dozen" might mean 13, 9, or just 12.

### When both twists apply

- Both conditions check the **original inputs**. "Menu total" always means the normal price before any twist.
- Effects apply in order: twist 1, then twist 2. If they clash, the newer one wins.
- For lists, rules apply to each item. Limits such as "only the first X" always apply last.
- The round 3 requirement says that both rules can apply at once.

### Exact meanings

Some twists could be read in more than one way, so the game uses these:

- **$Y extra for even item IDs** is added once to the order, not for each pizza.
- **One item is free** takes the menu price of one pizza off the total, even if another twist changed the price.
- **A dozen means X** also changes "2 dozen", to twice X.
- **Number words** are only "one" to "ten", not "dozen".
- **Digits of X or more** only counts text that is all digits, so not "2 dozen".
- **A distance shortcut** removes the 3 minutes per km, but not minutes added by other twists.

### Message style

Twists arrive as annoying messages passed on by the PM:

> oh, forgot to mention, item IDs ending in 4 are half price. Our CEO loves 4.

The message can be silly, but the rule must be clear.

## Tests

Each task has 10 tests, generated once per match from a correct solution that takes the twists as settings.

| Type | Usual count | Visible in |
|---|---|---|
| Normal | 4 | Round 1 shows the 2 trivial ones |
| Twist 1 | 3 | Round 2 shows 2 |
| Twist 2 | 3 | Round 3 shows 2, which also stay for repair |

- **Only 2 tests are visible at a time.** Old ones disappear, but all requirements stay on screen.
- All 10 run at every standup. Perfect code usually scores 4, then 7, then 10.
- The split varies a little, such as 5/2/3, so 4/10 isn't proof of innocence.

### How each type is picked

- **Trivial:** the handwritten tests above. Twists can never affect them.
- **Other normal tests:** inputs that no twist affects. These are **near misses**, such as an even item ID that doesn't end in 4, so overly broad code gets caught.
- **Twist 1:** inputs that trigger twist 1 but not twist 2.
- **Twist 2:** inputs that trigger twist 2. The 2 visible ones must not trigger twist 1.

### Checks before a match starts

Pick new twists or inputs if any of these fail:

1. Normal tests give the same answer with and without twists.
2. Perfect round 1 code fails every twist 1 and twist 2 test.
3. Perfect round 2 code passes every twist 1 test and fails every twist 2 test.
4. All 10 inputs are different.
5. Every answer is one of the allowed types, with no decimals.

## imwong

imwong's code **always passes the 2 visible tests**. About 15% of the time it is fully correct for the current round. Otherwise it contains one or more of these mistakes:

| Mistake | Meaning |
|---|---|
| Too broad | The twist applies to too many inputs |
| Too narrow | It only handles the visible examples |
| Forgets the past | An older rule is missing |

### Example

- Twist 1: a third off when the menu total is divisible by 75.
- Twist 2: item IDs ending in 4 are 50% off.
- Round 3 visible tests: (14, 2) → 20 and (24, 1) → 6.

imwong answers:

```python
def order_cost(item_id, qty):
    price = MENU[item_id] * qty
    # Premium discount engine v2
    if item_id % 2 == 0:
        price //= 2
    return price
```

| Input | Correct | imwong | Problem |
|---|---|---|---|
| (14, 2) | 20 | 20 | Visible test passes |
| (24, 1) | 6 | 6 | Visible test passes |
| (12, 1) | 30 | 15 | Too broad: every even ID is half price |
| (11, 15) | 100 | 150 | Forgot twist 1 |

The player sees two green tests and finds out at standup.

### How it works

- It uses prewritten templates filled in with this match's public rules. There is no AI service.
- Templates only use public requirements and the 2 visible tests. They never contain hidden inputs or future twists.
- Before showing a broken answer, the server checks that it passes both visible tests and fails at least 1 hidden test that correct code should pass by now. If not, it tries another template.
- Aim for about 5 broken templates and 1 correct one per task.
- Tone: extremely confident, neat code, serious comments.

## System tests

20 generated orders go through the whole system, using each player's real code. Functions pass their outputs to each other, as shown in each pack's "How it connects" table.

- An order passes if the **final answer** is correct. Any crash fails that order.
- Every function affects the final answer, so the imposter can do damage from any task.
- Connecting **only happens in the system tests**. In rounds, every function is tested alone with correct inputs, so nobody is stuck waiting for someone else.
- Dropped tasks use the server's correct version, without twists.

Aim for each active twist to matter in 3 or 4 of the 20 orders. Missing one twist alone then leaves at least 16 passing, which is still a win. Missing several usually loses. The pass mark is in `01-game-design.md`.

### Picking good orders

Random orders often miss a twist, or hide a mistake made earlier. So the server:

1. Makes about 1,500 random orders, with most rocks and engineers good, and some matches made on purpose.
2. Works out which twists change each order's final answer.
3. Picks 20 orders where every active twist matters in 3 or 4 of them.
4. If it can't, picks new twists and tries again.

Forgetting a twist can make a list too long or too short for the next player, whose code might then crash or might not. Orders where only that decides the result are never picked.

In a rough test with 6 players, this worked on about 1 in 3 to 1 in 6 tries, depending on the company. Each try took under 0.2 seconds, so it can run during the briefing.

### Standalone tasks in future packs

The three current packs have none, because an imposter with a standalone task is easy to spot and can't affect anyone else. If a later pack needs them, score each group separately, and give a connected group a weight equal to the number of functions in it.

## Adding another pack later

A new pack needs 6 connected functions that end in one final answer, normal rules, trivial tests, twists with a correct solution, and imwong templates.
