"""Geronimos, the pizza company. See docs/02-task-packs.md and docs/10-twist-values.md."""

import random
from fractions import Fraction

from app.packs._pack import (
    Inputs,
    Pack,
    Solve,
    Task,
    TwistRule,
    UnusableInputsError,
    Value,
    Working,
)

MENU = {11: 10, 12: 30, 14: 20, 15: 14, 17: 16, 22: 18, 24: 12, 25: 50, 27: 24}
COUPONS = {"SAVE5": 5, "PIZZA10": 10, "BIG20": 20}
UNKNOWN_CODES = ["", "FREE", "PIZZA5", "BIG50", "SAVE50"]  # Some look real on purpose
TOPPINGS = [
    *("ham", "corn", "basil", "olives", "garlic", "cheese"),
    *("spinach", "mushroom", "jalapeno", "pineapple", "pepperoni", "anchovies"),
]
WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
DOZENS = {"dozen": 1, "a dozen": 1, "2 dozen": 2}
QUANTITIES = [*(str(n) for n in range(1, 21)), *WORDS, *DOZENS]


def _total(working: Working) -> Value:
    total = Fraction(working["total"])
    if total.denominator != 1:
        raise UnusableInputsError
    return int(total)


def _add(working: Working, amount: int | Fraction) -> None:
    working["total"] += amount


def _toppings(rng: random.Random, most: int) -> list[str]:
    return rng.sample(TOPPINGS, rng.randint(0, most))


# read_quantity


def _read(text: str) -> Working:
    if text in DOZENS:
        return {"total": 12 * DOZENS[text]}
    return {"total": WORDS.index(text) + 1 if text in WORDS else int(text)}


def _dozen_means(working: Working, x: int, text: str) -> None:
    if text in DOZENS:
        _add(working, (x - 12) * DOZENS[text])


def _words_give_extra(working: Working, _: None, text: str) -> None:
    if text in WORDS:
        _add(working, 1)


def _big_digits_give_extra(working: Working, x: int, text: str) -> None:
    if text.isdigit() and int(text) >= x:
        _add(working, 1)


READ_QUANTITY = Task(
    name="read_quantity",
    parameters=("text",),
    sources=("text",),
    rule='Turn the text into a number. It can be "1" to "20", "one" to "ten", "dozen", '
    '"a dozen" or "2 dozen". A dozen is 12.',
    constants="",
    trivial=(("3",), ("5",)),
    begin=_read,
    finish=_total,
    twists=(
        TwistRule(
            "new_dozen",
            "A dozen now means {x}. This changes every text with the word dozen in it.",
            (9, 10, 11, 13, 14, 15),
            _dozen_means,
            lambda x, text: text in {"12", str(x), "ten"},
        ),
        TwistRule(
            "words_extra",
            'Number words, "one" to "ten", give one extra pizza. Digits and dozens don\'t.',
            (None,),
            _words_give_extra,
            lambda _, text: "dozen" in text or text in {"1", "10"},
        ),
        TwistRule(
            "big_digits_extra",
            "When the text is only digits and the number is {x} or more, give one extra pizza. "
            "Words and dozens don't count.",
            tuple(range(6, 15)),
            _big_digits_give_extra,
            lambda x, text: text == str(x - 1) or not text.isdigit(),
        ),
    ),
    random_inputs=lambda rng: (rng.choice(QUANTITIES),),
)


# order_cost


def _menu_total(item_id: int, qty: int) -> int:
    return MENU[item_id] * qty


def _half_price(working: Working, x: int, item_id: int, _: int) -> None:
    if item_id % 10 == x:
        working["total"] /= 2


def _double(working: Working, x: int, _: int, qty: int) -> None:
    if qty == x:
        working["total"] *= 2


def _one_free(working: Working, x: int, item_id: int, qty: int) -> None:
    if qty % x == 0:
        _add(working, -MENU[item_id])


def _even_ids_cost_extra(working: Working, x: int, item_id: int, _: int) -> None:
    if item_id % 2 == 0:
        _add(working, x)


def _third_off(working: Working, x: int, item_id: int, qty: int) -> None:
    if _menu_total(item_id, qty) % x == 0:
        working["total"] *= Fraction(2, 3)


ORDER_COST = Task(
    name="order_cost",
    parameters=("item_id", "qty"),
    sources=("item_id", "read_quantity"),
    rule="Return the menu total: the item's price from MENU, times the quantity.",
    constants=f"MENU = {MENU}",
    trivial=((11, 1), (11, 2)),
    begin=lambda item_id, qty: {"total": Fraction(_menu_total(item_id, qty))},
    finish=_total,
    twists=(
        TwistRule(
            "half_price",
            "Item IDs ending in {x} are half price.",
            (2, 4, 5, 7),
            _half_price,
            lambda x, item_id, _: item_id % 10 != x and item_id % 2 == x % 2,
        ),
        TwistRule(
            "double_price",
            "Orders of exactly {x} pizzas cost double.",
            tuple(range(3, 10)),
            _double,
            lambda x, _, qty: qty != x and (abs(qty - x) == 1 or qty % x == 0),
        ),
        TwistRule(
            "one_free",
            "When the quantity is a multiple of {x}, one pizza is free. "
            "Take its menu price off the total once.",
            (3, 4, 5, 6),
            _one_free,
            lambda x, _, qty: qty > x and qty % x != 0,
        ),
        TwistRule(
            "even_ids_extra",
            "When the item ID is even, add ${x} to the order once, not for each pizza.",
            (2, 4, 6),
            _even_ids_cost_extra,
            lambda _, item_id, qty: item_id % 2 == 1 and qty % 2 == 0,
        ),
        TwistRule(
            "third_off",
            "When the menu total (price times quantity, before any other rule) is divisible "
            "by {x}, take a third off.",
            (30, 60, 75, 90),
            _third_off,
            lambda x, item_id, qty: _menu_total(item_id, qty) > x,
        ),
    ),
    random_inputs=lambda rng: (rng.choice(list(MENU)), rng.randint(1, 24)),
)


# check_toppings


def _fits(working: Working) -> Value:
    toppings: list[str] = working["toppings"]
    return toppings[: working["limit"]]


def _out_of_stock(working: Working, x: str, *_: list[str]) -> None:
    working["toppings"] = [t for t in working["toppings"] if t != x]


def _long_names(working: Working, x: int, *_: list[str]) -> None:
    working["toppings"] = [t for t in working["toppings"] if len(t) < x]


def _too_many_allergies(working: Working, x: int, _: list[str], allergies: list[str]) -> None:
    if len(allergies) >= x:
        working["toppings"] = []


def _only_first(working: Working, x: int, *_: list[str]) -> None:
    working["limit"] = x


def _random_toppings(rng: random.Random) -> Inputs:
    toppings = rng.sample(TOPPINGS, rng.randint(1, 5))
    allergies = rng.sample([*toppings, *rng.sample(TOPPINGS, 2)], rng.randint(0, 3))
    return toppings, list(dict.fromkeys(allergies))


CHECK_TOPPINGS = Task(
    name="check_toppings",
    parameters=("toppings", "allergies"),
    sources=("toppings", "allergies"),
    rule="Return a list of the toppings that aren't in the allergies list, in the same order.",
    constants="",
    trivial=((["ham", "corn"], ["corn"]), (["basil"], [])),
    begin=lambda toppings, allergies: {
        "toppings": [t for t in toppings if t not in allergies],
        "limit": None,
    },
    finish=_fits,
    twists=(
        TwistRule(
            "out_of_stock",
            "We're out of {x}. Leave it off every pizza.",
            tuple(t for t in TOPPINGS if t not in {"ham", "corn", "basil"}),
            _out_of_stock,
            lambda x, toppings, _: any(t != x and t[0] == x[0] for t in toppings),
        ),
        TwistRule(
            "long_names",
            "Topping names with {x} or more letters don't fit on the label. Leave them off.",
            (7, 8, 9),
            _long_names,
            lambda x, toppings, _: any(len(t) == x - 1 for t in toppings),
        ),
        TwistRule(
            "too_many_allergies",
            "With {x} or more allergies, return an empty list, whatever the allergies are.",
            (2, 3),
            _too_many_allergies,
            lambda x, _, allergies: len(allergies) == x - 1,
        ),
        TwistRule(
            "only_first",
            "Only the first {x} toppings fit. Count them after leaving off everything else "
            "that has to go.",
            (2, 3),
            _only_first,
            lambda x, toppings, _: len(toppings) >= x,
        ),
    ),
    random_inputs=_random_toppings,
)


# bake_time


def _multiples_bake_longer(working: Working, x: int, qty: int, _: list[str]) -> None:
    if qty % x == 0:
        _add(working, 5)


def _second_oven(working: Working, x: int, qty: int, _: list[str]) -> None:
    if qty > x:
        _add(working, 4)


def _burns(working: Working, x: str, _: int, toppings: list[str]) -> None:
    if x in toppings:
        _add(working, 6)


def _many_toppings(working: Working, x: int, _: int, toppings: list[str]) -> None:
    if len(toppings) >= x:
        _add(working, 8)


BAKE_TIME = Task(
    name="bake_time",
    parameters=("qty", "toppings"),
    sources=("read_quantity", "check_toppings"),
    rule="Return the baking time: 10 minutes, plus 2 for each pizza, plus 3 for each topping "
    "in the list.",
    constants="",
    trivial=((1, ["ham"]), (2, ["ham", "corn"])),
    begin=lambda qty, toppings: {"total": 10 + 2 * qty + 3 * len(toppings)},
    finish=_total,
    twists=(
        TwistRule(
            "multiples_bake_longer",
            "When the number of pizzas is a multiple of {x}, baking takes 5 minutes longer.",
            (3, 4, 5, 6),
            _multiples_bake_longer,
            lambda x, qty, _: qty > x and qty % x != 0,
        ),
        TwistRule(
            "second_oven",
            "More than {x} pizzas need a second oven. Add 4 minutes.",
            tuple(range(6, 13)),
            _second_oven,
            lambda x, qty, _: qty in {x, x - 1},
        ),
        TwistRule(
            "burns",
            "Any {x} on the pizza burns. Add 6 minutes.",
            ("cheese", "garlic", "pineapple"),
            _burns,
            lambda _, __, toppings: len(toppings) >= 2,
        ),
        TwistRule(
            "many_toppings",
            "{x} or more toppings take longer. Add 8 minutes.",
            (3, 4),
            _many_toppings,
            lambda x, _, toppings: len(toppings) == x - 1,
        ),
    ),
    random_inputs=lambda rng: (rng.randint(1, 24), _toppings(rng, 5)),
)


# deliver


def _shortcut(working: Working, x: int, km: int, _: int) -> None:
    if km % 10 == x:
        _add(working, -3 * km)


def _out_of_fuel(working: Working, x: int, km: int, _: int) -> None:
    if km > x:
        _add(working, 10)


def _nap(working: Working, x: int, _: int, baking: int) -> None:
    if baking > x:
        _add(working, 7)


def _red_lights(working: Working, x: int, km: int, _: int) -> None:
    if km % x == 0:
        _add(working, 5)


DELIVER = Task(
    name="deliver",
    parameters=("km", "baking"),
    sources=("km", "bake_time"),
    rule="Return the total minutes: the baking time, plus 3 for each km.",
    constants="",
    trivial=((2, 15), (4, 20)),
    begin=lambda km, baking: {"total": baking + 3 * km},
    finish=_total,
    twists=(
        TwistRule(
            "shortcut",
            "Distances ending in {x} have a shortcut. Don't add the 3 minutes for each km.",
            (1, 3, 5, 6, 7, 8, 9),
            _shortcut,
            lambda x, km, _: km % 10 != x and km % 2 == x % 2,
        ),
        TwistRule(
            "out_of_fuel",
            "Going more than {x} km runs out of fuel. Add 10 minutes.",
            (8, 10, 12),
            _out_of_fuel,
            lambda x, km, _: km in {x, x - 1},
        ),
        TwistRule(
            "nap",
            "When baking takes more than {x} minutes, the driver naps. Add 7 minutes.",
            (35, 40, 45),
            _nap,
            lambda x, km, baking: baking <= x < baking + 3 * km,
        ),
        TwistRule(
            "red_lights",
            "When the distance is a multiple of {x} km, there are red lights. Add 5 minutes.",
            (3, 5, 6, 7),
            _red_lights,
            lambda x, km, _: km > x and km % x != 0,
        ),
    ),
    random_inputs=lambda rng: (rng.randint(1, 20), rng.randint(12, 60)),
)


# final_bill


def _begin_bill(cost: int, code: str, minutes: int) -> Working:
    return {"total": cost, "coupon": COUPONS.get(code, 0), "late_after": 30, "lowest": 0} | {
        "minutes": minutes
    }


def _finish_bill(working: Working) -> Value:
    apology = max(0, working["minutes"] - working["late_after"])
    bill: int = working["total"] - working["coupon"] - apology
    return max(working["lowest"], bill)


def _double_coupon(working: Working, x: str, _: int, code: str, __: int) -> None:
    if code.startswith(x):
        working["coupon"] *= 2


def _expired(working: Working, x: str, _: int, code: str, __: int) -> None:
    if code == x:
        working["coupon"] = 0


def _big_spender(working: Working, x: int, cost: int, *_: object) -> None:
    if cost >= x:
        _add(working, -7)


def _later_apology(working: Working, x: int, *_: object) -> None:
    working["late_after"] = x


def _lowest_bill(working: Working, _: None, *__: object) -> None:
    working["lowest"] = 5


FINAL_BILL = Task(
    name="final_bill",
    parameters=("cost", "code", "minutes"),
    sources=("order_cost", "code", "deliver"),
    rule="Take the coupon's value in COUPONS off the cost, then take off $1 for every minute "
    "over 30. Unknown codes do nothing. The bill can't go below 0.",
    constants=f"COUPONS = {COUPONS}".replace("'", '"'),
    trivial=((50, "SAVE5", 20), (30, "", 30)),
    begin=_begin_bill,
    finish=_finish_bill,
    twists=(
        TwistRule(
            "double_coupon",
            "Coupon codes starting with {x} count double.",
            ("P", "B"),
            _double_coupon,
            lambda x, _, code, __: code in COUPONS and not code.startswith(x),
        ),
        TwistRule(
            "expired",
            "The code {x} has expired. It does nothing now.",
            ("PIZZA10", "BIG20"),
            _expired,
            lambda x, _, code, __: code in COUPONS and code != x,
        ),
        TwistRule(
            "big_spender",
            "When the cost is ${x} or more, take another $7 off.",
            (80, 100),
            _big_spender,
            lambda x, cost, _, __: x - 20 <= cost < x,
        ),
        TwistRule(
            "later_apology",
            "The $1 a minute apology now only counts minutes over {x}, instead of 30.",
            (35, 40, 45),
            _later_apology,
            lambda _, __, ___, minutes: 25 <= minutes <= 30,
        ),
        TwistRule(
            "lowest_bill",
            "The bill can't go below $5 any more, instead of 0.",
            (None,),
            _lowest_bill,
            lambda _, cost, __, ___: cost <= 30,
        ),
    ),
    random_inputs=lambda rng: (
        2 * rng.randint(5, rng.choice([20, 75])),
        rng.choice([*COUPONS, *COUPONS, *UNKNOWN_CODES]),
        rng.randint(15, 60),
    ),
)


def _random_order(rng: random.Random, _: Solve) -> dict[str, Value]:
    toppings, allergies = _random_toppings(rng)
    return {
        "text": rng.choice([*QUANTITIES, *WORDS, *DOZENS, *DOZENS]),
        "item_id": rng.choice(list(MENU)),
        "toppings": toppings,
        "allergies": allergies,
        "km": rng.randint(1, 15),
        "code": rng.choice([*COUPONS, *COUPONS, *UNKNOWN_CODES]),
    }


GERONIMOS = Pack(
    tasks=(READ_QUANTITY, ORDER_COST, CHECK_TOPPINGS, BAKE_TIME, DELIVER, FINAL_BILL),
    random_order=_random_order,
)
