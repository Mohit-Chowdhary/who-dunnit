# 10 - Twist values

The exact values that X and Y can take. They were checked with a throwaway script, and every listed twist can fill its 3 tests with at least one other twist.

The rules themselves are in `02-task-packs.md` and `08-more-packs.md`. These values avoid the trivial tests on purpose, so rerun the checks if you change any.

## Geronimos

| Task | Twist | Values |
|---|---|---|
| `read_quantity` | A dozen means X | 9, 10, 11, 13, 14, 15 |
| | Number words give one extra | Fixed |
| | Digits of X or more give one extra | 6 to 14 |
| `order_cost` | Item IDs ending in X are 50% off | 2, 4, 5, 7 |
| | Quantity X is charged double | 3 to 9 |
| | One free when quantity is a multiple of X | 3 to 6 |
| | Even item IDs cost $Y extra | 2, 4, 6 |
| | A third off when the menu total is divisible by X | 30, 60, 75, 90 |
| `check_toppings` | Topping X is out of stock | Any except ham, corn and basil |
| | Names of X or more letters are dropped | 7, 8, 9 |
| | X or more allergies means no toppings | 2, 3 |
| | Only the first X fit | 2, 3 |
| `bake_time` | Multiples of X add 5 | 3 to 6 |
| | More than X pizzas adds 4 | 6 to 12 |
| | Topping X adds 6 | cheese, garlic, pineapple |
| | X or more toppings add 8 | 3, 4 |
| `deliver` | Distances ending in X take no travel time | 1, 3, 5, 6, 7, 8, 9 |
| | More than X km adds 10 | 8, 10, 12 |
| | Baking over X minutes adds 7 | 35, 40, 45 |
| | Multiples of X km add 5 | 3, 5, 6, 7 |
| `final_bill` | Codes starting with X count double | P, B |
| | Code X has expired | PIZZA10, BIG20 |
| | Costs of $X or more get $7 off | 80, 100 |
| | Apology starts after X minutes | 35, 40, 45 |
| | Never below $5 | Fixed |

## mvideo

| Task | Twist | Values |
|---|---|---|
| `gather_silicon` | Minimum is now X | 55, 60, 65, 70 |
| | Rocks of X or more are fake | 85, 90, 95 |
| | Multiples of X are cursed | 7, 9, 11 |
| | Only the first X good rocks | 2, 3 |
| `melt` | Rocks of X or more are 1 bigger | 70, 75, 80 |
| | Odd percentages are 1 smaller | Fixed |
| | Multiples of X are 1 smaller | 7, 8, 9 |
| `cut_shape` | Size 0 becomes the blade's size | Fixed |
| | Blade X cuts like X + 1 | 2, 4, 6 |
| | Leftovers of X go up by 1 | 1, 4 |
| `fit_into_gpu` | Chips within X also fit | 1, 2 |
| | Chips of size X fit anywhere | 0, 2, 3, 4 |
| | Slots of X or bigger need a chip 1 smaller | 4, 5 |
| | Slots of size X are broken | 0, 1 |
| `cool_gpu` | Total of X or more adds 2 fans | 20, 25, 30 |
| | Each wafer of size X adds a fan | 7, 8, 9 |
| | No fans if nothing fits | Fixed |
| `price_gpu` | Paperweight costs $X | 5, 10 |
| | X or more chips double the price | 3, 4 |
| | More than X fans adds $30 | 4, 5 |
| | An even number of fans adds $15 | Fixed |

## blaute

| Task | Twist | Values |
|---|---|---|
| `poach_closeai_engineers` | Minimum is now X | 110, 120, 130 |
| | X or more leave | 160, 170, 180 |
| | Names starting with X always get in | a, f, g, h |
| | Only the first X hires | 2, 3 |
| `burn_money` | Names of X or more letters cost $20 extra | 5, 6 |
| | Every Xth engineer costs $50 extra | 3, 4 |
| | Names ending in X are free | a, n, s |
| `machine_learn` | The letter X or more times doesn't count | 2, 3 |
| | Words ending in the letter also count | Fixed |
| | Letter X matches anything | z, s, x |
| | Words of X or more letters count double | 4, 5, 6 |
| `hype_level` | "AGI" adds 30 | Fixed |
| | More than X "!" loses 10 | 2, 3 |
| | Score of X or more adds 25 | 3, 4 |
| `solve_p_np` | Within $10 also counts | Fixed |
| | Neighbours can't pair | Fixed |
| | A payment can pair with itself | Fixed |
| | Groups of three also count | Fixed |
| | Payments of $X can't be used | 20, 30, 50, 60 |
| `launch_ipo` | Hype of X or more adds $25 | 60, 80 |
| | Spending over $X costs $30 | 150, 200 |
| | X or more solutions add $100 | 2, 3 |
| | Any payment over $X costs $40 | 60, 70 |
| | Price can't go above $X | 550, 600 |

## Orders that never work

The generator skips these by itself, but don't be surprised by them:

- `fit_into_gpu`: broken slots or bigger slots as twist 1, then "within X" as twist 2
- `fit_into_gpu`: broken slots of size 0, then chips of size 0 fitting anywhere
- `machine_learn`: "the letter 3 or more times" together with "4 or 5 or more letters count double", in either order
- `poach_closeai_engineers`: spies as twist 1, then a new minimum as twist 2

Some other number choices also fail, such as a discount that leaves half a dollar. Those are re-picked too.

## Word lists used

- **Engineers:** amanda, alana, ariana, anna, ana, bobby, bob, cyrus, dmitri, ed, fatima, gus, hannah, ivan, jo, kim, lillian, leo, maxim, nadia, otto, priya, eleanor
- **Tweets:** "AGI soon!", "we are so back!!", "big news", "AGI is here!!!!", "trust me bro!!!!!", "no comment", "AGI achieved internally", "launching today!!!", "hello"
