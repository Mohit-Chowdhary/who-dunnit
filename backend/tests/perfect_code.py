"""Writes the code a perfect player would, using only the requirements they can read.

It shares nothing with the game's own solutions, so the two check each other.
"""

import re

START = {
    "read_quantity": """def read_quantity(text):
    words = "one two three four five six seven eight nine ten".split()
    dozen, word_extra, big = 12, 0, 99
""",
    "order_cost": """def order_cost(item_id, qty):
    price = MENU[item_id]
    total = price * qty
""",
    "check_toppings": """def check_toppings(toppings, allergies):
    left = [t for t in toppings if t not in allergies]
    limit = 99
""",
    "bake_time": """def bake_time(qty, toppings):
    total = 10 + qty * 2 + len(toppings) * 3
""",
    "deliver": """def deliver(km, baking):
    total = baking + km * 3
""",
    "final_bill": """def final_bill(cost, code, minutes):
    off, free_until, lowest, extra = COUPONS.get(code, 0), 30, 0, 0
""",
}

END = {
    "read_quantity": """    if text.endswith("dozen"):
        return dozen * 2 if text[0] == "2" else dozen
    if text in words:
        return words.index(text) + 1 + word_extra
    return int(text) + (int(text) >= big)
""",
    "order_cost": "    return total\n",
    "check_toppings": "    return left[:limit]\n",
    "bake_time": "    return total\n",
    "deliver": "    return total\n",
    "final_bill": """    late = minutes - free_until if minutes > free_until else 0
    return max(cost - off - extra - late, lowest)
""",
}

# What each rule means, in the order the rules arrive
RULES = {
    "read_quantity": {
        r"A dozen now means (\w+)": "dozen = {}",
        r"Number words": "word_extra = 1",
        r"only digits and the number is (\w+) or more": "big = {}",
    },
    "order_cost": {
        r"IDs ending in (\w+) are half price": "if str(item_id)[-1] == '{}': total = total / 2",
        r"exactly (\w+) pizzas cost double": "if qty == {}: total = total * 2",
        r"multiple of (\w+), one pizza is free": "if qty % {} == 0: total = total - price",
        r"ID is even, add \$(\w+)": "if item_id % 2 == 0: total = total + {}",
        r"divisible by (\w+), take a third off": "if price * qty % {} == 0: total = total * 2 / 3",
    },
    "check_toppings": {
        r"out of (\w+)": "left = [t for t in left if t != '{}']",
        r"with (\w+) or more letters": "left = [t for t in left if len(t) < {}]",
        r"With (\w+) or more allergies": "if len(allergies) >= {}: left = []",
        r"Only the first (\w+) toppings": "limit = {}",
    },
    "bake_time": {
        r"multiple of (\w+)": "if qty % {} == 0: total += 5",
        r"More than (\w+) pizzas": "if qty > {}: total += 4",
        r"Any (\w+) on the pizza burns": "if '{}' in toppings: total += 6",
        r"(\w+) or more toppings take longer": "if len(toppings) >= {}: total += 8",
    },
    "deliver": {
        r"ending in (\w+) have a shortcut": "if str(km)[-1] == '{}': total -= km * 3",
        r"more than (\w+) km": "if km > {}: total += 10",
        r"more than (\w+) minutes": "if baking > {}: total += 7",
        r"multiple of (\w+) km": "if km % {} == 0: total += 5",
    },
    "final_bill": {
        r"starting with (\w+) count double": "if code.startswith('{}'): off *= 2",
        r"The code (\w+) has expired": "if code == '{}': off = 0",
        r"cost is \$(\w+) or more": "if cost >= {}: extra = 7",
        r"minutes over (\w+), instead": "free_until = {}",
        r"can't go below \$5": "lowest = 5",
    },
}


def perfect_code(task: str, starter_code: str, requirements: list[str]) -> str:
    """The starter code's constants, then a function that follows every requirement."""
    lines = []
    for rule in requirements[1:]:  # The first one is the normal rule
        if rule.startswith("Both new rules"):
            continue
        found = [
            line.format(*match.groups())
            for pattern, line in RULES[task].items()
            if (match := re.search(pattern, rule))
        ]
        assert len(found) == 1, f"{task}: {rule!r} should have exactly one meaning, not {found}"
        lines.append(f"    {found[0]}\n")
    constants = starter_code.split("def ")[0]
    return constants + START[task] + "".join(lines) + END[task]
