"""imwong's ideas about pizza. Every answer is checked before it's shown, so these can be silly."""

from app.imwong._template import Fix, Template

READ_QUANTITY = Template(
    start="""\
words = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
if "dozen" in text:
    total = 24 if text.startswith("2") else 12
elif text in words:
    total = words.index(text) + 1
else:
    total = int(text)""",
    end="return total",
    forgets=(
        ('total = 24 if text.startswith("2") else 12', "total = 12"),
        ('if "dozen" in text:', 'if text == "dozen":'),
        ("total = words.index(text) + 1", "total = words.index(text)"),
        ("total = int(text)", "total = int(text[0])"),
    ),
    fixes={
        "new_dozen": Fix(
            'if "dozen" in text:\n    total = total // 12 * {x}',
            (
                "if total % 12 == 0:\n    total = total // 12 * {x}",
                "if total >= 10:\n    total = total * {x} // 12",
                'if "dozen" in text:\n    total = {x}',
            ),
            ("if text in {text}:\n    total = total // 12 * {x}",),
        ),
        "words_extra": Fix(
            "if text in words:\n    total += 1",
            ("if not text.isdigit():\n    total += 1", "total += 1"),
            ("if text in {text}:\n    total += 1",),
        ),
        "big_digits_extra": Fix(
            "if text.isdigit() and int(text) >= {x}:\n    total += 1",
            (
                "if total >= {x}:\n    total += 1",
                "if text.isdigit():\n    total += 1",
                "if text.isdigit() and int(text) >= {less}:\n    total += 1",
            ),
            (
                "if text in {text}:\n    total += 1",
                "if text.isdigit() and int(text) > {x}:\n    total += 1",
            ),
        ),
    },
)

ORDER_COST = Template(
    start="price = MENU[item_id]\ntotal = price * qty",
    end="return total",
    forgets=(
        ("total = price * qty", "total = price * min(qty, 10)"),
        ("total = price * qty", "total = price * (qty % 12 or 12)"),
    ),
    fixes={
        "half_price": Fix(
            "if item_id % 10 == {x}:\n    total /= 2",
            (
                "if item_id % 2 == {parity}:\n    total /= 2",
                "if item_id % 10 >= {x}:\n    total /= 2",
                "total /= 2",
            ),
            ("if item_id in {item_id}:\n    total /= 2", "if qty in {qty}:\n    total /= 2"),
        ),
        "double_price": Fix(
            "if qty == {x}:\n    total *= 2",
            (
                "if qty >= {x}:\n    total *= 2",
                "if qty % {x} == 0:\n    total *= 2",
                "total *= 2",
            ),
            ("if item_id in {item_id} and qty == {x}:\n    total *= 2",),
        ),
        "one_free": Fix(
            "if qty % {x} == 0:\n    total -= price",
            (
                "if qty >= {x}:\n    total -= price",
                "total -= price * (qty // {x})",
                "total -= price",
            ),
            (
                "if qty in {qty}:\n    total -= price",
                "if qty == {x}:\n    total -= price",
            ),
        ),
        "even_ids_extra": Fix(
            "if item_id % 2 == 0:\n    total += {x}",
            (
                "if total % 2 == 0:\n    total += {x}",
                "if item_id % 2 == 0 or qty % 2 == 0:\n    total += {x}",
                "if item_id >= 12:\n    total += {x}",
            ),
            ("if item_id in {item_id}:\n    total += {x}", "if qty in {qty}:\n    total += {x}"),
        ),
        "third_off": Fix(
            "if price * qty % {x} == 0:\n    total = total * 2 / 3",
            (
                "if price * qty >= {x}:\n    total = total * 2 / 3",
                "if price * qty % 3 == 0:\n    total = total * 2 / 3",
                "total = total * 2 / 3",
            ),
            (
                "if item_id in {item_id}:\n    total = total * 2 / 3",
                "if price * qty == {x}:\n    total = total * 2 / 3",
            ),
        ),
    },
)

CHECK_TOPPINGS = Template(
    start="left = [t for t in toppings if t not in allergies]\nlimit = len(toppings)",
    end="return left[:limit]",
    forgets=(
        ("if t not in allergies]", "if t not in allergies[:1]]"),
        ("left = [t for t in toppings if t not in allergies]", "left = toppings"),
        ("return left[:limit]", "return sorted(left)[:limit]"),
    ),
    fixes={
        "out_of_stock": Fix(
            'left = [t for t in left if t != "{x}"]',
            (
                'left = [t for t in left if t[0] != "{first}"]',
                'if "{x}" in left:\n    left = left[:left.index("{x}")]',
            ),
            (
                'if toppings in {toppings}:\n    left = [t for t in left if t != "{x}"]',
                'if toppings[0] == "{x}":\n    left = left[1:]',
            ),
        ),
        "long_names": Fix(
            "left = [t for t in left if len(t) < {x}]",
            (
                "left = [t for t in left if len(t) < {less}]",
                "left = [t for t in left if len(t) < 5]",
                "if max(map(len, toppings)) >= {x}:\n    left = []",
            ),
            (
                "left = [t for t in left if len(t) <= {x}]",
                "if toppings in {toppings}:\n    left = [t for t in left if len(t) < {x}]",
            ),
        ),
        "too_many_allergies": Fix(
            "if len(allergies) >= {x}:\n    left = []",
            (
                "if len(allergies) >= {less}:\n    left = []",
                "if len(toppings) >= {x}:\n    left = []",
                "left = []",
            ),
            (
                "if len(allergies) == {x}:\n    left = []",
                "if allergies in {allergies}:\n    left = []",
            ),
        ),
        "only_first": Fix(
            "limit = {x}",
            ("left = [t for t in toppings[:{x}] if t not in allergies]",),
            (
                "if toppings in {toppings}:\n    limit = {x}",
                "if not allergies:\n    limit = {x}",
                "if allergies:\n    limit = {x}",
            ),
        ),
    },
)

BAKE_TIME = Template(
    start="total = 10 + 2 * qty + 3 * len(toppings)",
    end="return total",
    forgets=(
        ("3 * len(toppings)", "3 * max(1, len(toppings))"),
        ("3 * len(toppings)", "3 * min(3, len(toppings))"),
        ("2 * qty", "2 * min(qty, 12)"),
    ),
    fixes={
        "multiples_bake_longer": Fix(
            "if qty % {x} == 0:\n    total += 5",
            (
                "if qty >= {x}:\n    total += 5",
                "total += 5 * (qty // {x})",
                "total += 5",
            ),
            ("if qty in {qty}:\n    total += 5", "if qty == {x}:\n    total += 5"),
        ),
        "second_oven": Fix(
            "if qty > {x}:\n    total += 4",
            (
                "if qty >= {less}:\n    total += 4",
                "total += 4 * (qty // {x})",
                "if total > 20:\n    total += 4",
            ),
            (
                "if qty in {qty}:\n    total += 4",
                "if toppings and qty > {x}:\n    total += 4",
            ),
        ),
        "burns": Fix(
            'if "{x}" in toppings:\n    total += 6',
            (
                "if len(toppings) >= 2:\n    total += 6",
                'if any(t[0] == "{first}" for t in toppings):\n    total += 6',
                "total += 6",
            ),
            (
                "if toppings in {toppings}:\n    total += 6",
                'if toppings and toppings[0] == "{x}":\n    total += 6',
            ),
        ),
        "many_toppings": Fix(
            "if len(toppings) >= {x}:\n    total += 8",
            (
                "if len(toppings) >= {less}:\n    total += 8",
                "if qty >= {x}:\n    total += 8",
                "total += 8",
            ),
            (
                "if len(toppings) == {x}:\n    total += 8",
                "if toppings in {toppings}:\n    total += 8",
            ),
        ),
    },
)

DELIVER = Template(
    start="total = baking + 3 * km",
    end="return total",
    forgets=(
        ("3 * km", "3 * min(km, 10)"),
        ("baking + 3", "min(baking, 45) + 3"),
    ),
    fixes={
        "shortcut": Fix(
            "if km % 10 == {x}:\n    total -= 3 * km",
            (
                "if km % 2 == {parity}:\n    total -= 3 * km",
                "if km >= {x}:\n    total -= 3 * km",
                "total -= 3 * km",
            ),
            ("if km == {x}:\n    total -= 3 * km", "if baking in {baking}:\n    total -= 3 * km"),
        ),
        "out_of_fuel": Fix(
            "if km > {x}:\n    total += 10",
            (
                "if km >= {less}:\n    total += 10",
                "total += 10 * (km // {x})",
                "if total > 60:\n    total += 10",
            ),
            ("if km in {km}:\n    total += 10", "if km == {x} + 1:\n    total += 10"),
        ),
        "nap": Fix(
            "if baking > {x}:\n    total += 7",
            (
                "if total > {x}:\n    total += 7",
                "if baking > 20:\n    total += 7",
                "total += 7",
            ),
            (
                "if baking in {baking}:\n    total += 7",
                "if km in {km}:\n    total += 7",
            ),
        ),
        "red_lights": Fix(
            "if km % {x} == 0:\n    total += 5",
            ("if km >= {x}:\n    total += 5", "total += 5 * (km // {x})", "total += 5"),
            ("if km in {km}:\n    total += 5", "if km == {x}:\n    total += 5"),
        ),
    },
)

FINAL_BILL = Template(
    start="off = COUPONS.get(code, 0)\nlate_after = 30\nlowest = 0",
    end="late = max(0, minutes - late_after)\nreturn max(lowest, cost - off - late)",
    forgets=(
        ("COUPONS.get(code, 0)", "COUPONS.get(code, 5)"),
        ("COUPONS.get(code, 0)", "5 if code else 0"),
        ("late = max(0, minutes - late_after)", "late = minutes - late_after"),
        ("late = max(0, minutes - late_after)", "late = 0"),
        ("return max(lowest, cost - off - late)", "return cost - off - late"),
    ),
    fixes={
        "double_coupon": Fix(
            'if code.startswith("{x}"):\n    off *= 2',
            ("off *= 2", "if off >= 10:\n    off *= 2", 'if "{x}" in code:\n    off = 20'),
            ("if cost in {cost}:\n    off *= 2", "if code and cost >= 50:\n    off *= 2"),
        ),
        "expired": Fix(
            'if code == "{x}":\n    off = 0',
            ("off = 0", "if off >= 10:\n    off = 0", "if minutes > 20:\n    off = 0"),
            ("if cost in {cost}:\n    off = 0", "if minutes in {minutes}:\n    off = 0"),
        ),
        "big_spender": Fix(
            "if cost >= {x}:\n    cost -= 7",
            ("cost -= 7", "if cost >= 50:\n    cost -= 7", "if cost > 30:\n    cost -= 7"),
            ("if cost in {cost}:\n    cost -= 7", "if cost - off >= {x}:\n    cost -= 7"),
        ),
        "later_apology": Fix(
            "late_after = {x}",
            (
                "late_after = 60",
                "late_after = minutes",
            ),
            (
                "if minutes > {x}:\n    late_after = {x}",
                "if code:\n    late_after = {x}",
                "if cost in {cost}:\n    late_after = {x}",
            ),
        ),
        "lowest_bill": Fix(
            "lowest = 5",
            ("lowest = 5\ncost = min(cost, 30)", "lowest = 5\nlate_after = 0"),
            (
                "if off:\n    lowest = 5",
                "if cost in {cost}:\n    lowest = 5",
                "if cost < 20:\n    lowest = 5",
            ),
        ),
    },
)

GERONIMOS = {
    "read_quantity": READ_QUANTITY,
    "order_cost": ORDER_COST,
    "check_toppings": CHECK_TOPPINGS,
    "bake_time": BAKE_TIME,
    "deliver": DELIVER,
    "final_bill": FINAL_BILL,
}
