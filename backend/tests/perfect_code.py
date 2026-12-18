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
    "gather_silicon": """def gather_silicon(rocks):
    lowest, highest, cursed, room = 50, 1000, 1000, 1000
""",
    "melt": """def melt(rocks):
    wafers = [int(str(rock)[:-1] or 0) for rock in rocks]
    places = range(len(rocks))
""",
    "cut_shape": """def cut_shape(wafers, blade):
    left = [wafer - wafer // blade * blade for wafer in wafers]
    chips = left[:]
    places = range(len(wafers))
""",
    # Crashes if someone else made too many chips, as many players' code would
    "fit_into_gpu": """def fit_into_gpu(chips, slots):
    places = range(len(chips))
    ok = [chips[i] == slots[i] for i in places]
""",
    "cool_gpu": """def cool_gpu(fitted, wafers):
    size = 0
    for wafer in wafers:
        size += wafer
    fans = fitted + int(size / 10)
""",
    "price_gpu": """def price_gpu(fitted, fans):
    price = fitted * 100 + fans * 20
""",
    "poach_closeai_engineers": """def poach_closeai_engineers(names, smartness):
    smart = dict(zip(names, smartness))
    team = {name for name in names if smart[name] >= 100}
    desks = 1000
""",
    "burn_money": """def burn_money(team):
    cost = {name: len(name) * 10 for name in team}
""",
    "machine_learn": """def machine_learn(letters, words, money, cutoff):
    places = range(len(letters))
    ok = [words[i].startswith(letters[i]) for i in places]
    long = 1000
""",
    "hype_level": """def hype_level(score, tweet):
    marks = len(tweet) - len(tweet.replace("!", ""))
    hype = score * 20 + marks * 5
""",
    "solve_p_np": """def solve_p_np(money, target):
    slack, closest, threes, cursed = 0, 1, False, None
    itself = False
""",
    "launch_ipo": """def launch_ipo(hype, money, solutions):
    price, highest = 500 + hype + solutions * 50 - sum(money), 10000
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
    "gather_silicon": """    good = []
    for rock in rocks:
        if lowest <= rock < highest and rock % cursed and len(good) < room:
            good.append(rock)
    return good
""",
    "melt": "    return wafers\n",
    "cut_shape": "    return chips\n",
    "fit_into_gpu": "    return ok.count(True)\n",
    "cool_gpu": "    return fans\n",
    "price_gpu": "    return price\n",
    "poach_closeai_engineers": "    return [name for name in names if name in team][:desks]\n",
    "burn_money": "    return list(cost.values())\n",
    "machine_learn": """    total = 0
    for i in places:
        if money[i] <= cutoff and ok[i]:
            total += 2 if len(words[i]) >= long else 1
    return total
""",
    "hype_level": "    return hype\n",
    "solve_p_np": """    found = 0
    for a in range(len(money)):
        for b in range(a, len(money)):
            if cursed in (money[a], money[b]):
                continue
            allowed = itself if a == b else b - a >= closest
            found += allowed and abs(money[a] + money[b] - target) <= slack
            for c in range(b + 1, len(money)):
                if threes and a < b and money[c] != cursed:
                    found += abs(money[a] + money[b] + money[c] - target) <= slack
    return found
""",
    "launch_ipo": """    price = price if price < highest else highest
    return price if price > 0 else 0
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
    "gather_silicon": {
        r"now need (\w+) or more": "lowest = {}",
        r"Rocks of (\w+) or more are too good": "highest = {}",
        r"multiple of (\w+) are cursed": "cursed = {}",
        r"first (\w+) good rocks": "room = {}",
    },
    "melt": {
        r"of (\w+) or more come out 1 size bigger": (
            "wafers = [wafers[i] + 1 if rocks[i] >= {} else wafers[i] for i in places]"
        ),
        r"odd %": "wafers = [wafers[i] - 1 if rocks[i] & 1 else wafers[i] for i in places]",
        r"multiple of (\w+) are brittle": (
            "wafers = [wafers[i] if rocks[i] % {} else wafers[i] - 1 for i in places]"
        ),
    },
    "cut_shape": {
        r"chip is the blade's size": "chips = [chips[i] if left[i] else blade for i in places]",
        r"Blade (\w+) is blunt": (
            "chips = [wafer % (blade + 1) for wafer in wafers] if blade == {} else chips"
        ),
        r"leaves exactly (\w+), polish": (
            "chips = [chips[i] + 1 if left[i] == {} else chips[i] for i in places]"
        ),
    },
    "fit_into_gpu": {
        r"up to (\w+) bigger or smaller": (
            "ok = [ok[i] or -{0} <= chips[i] - slots[i] <= {0} for i in places]"
        ),
        r"Chips of size (\w+) fit in any": "ok = [ok[i] or chips[i] == {} for i in places]",
        r"size (\w+) or bigger only fit": (
            "ok = [slots[i] - chips[i] == 1 if slots[i] >= {} else ok[i] for i in places]"
        ),
        r"size (\w+) are broken": "ok = [ok[i] and slots[i] != {} for i in places]",
    },
    "cool_gpu": {
        r"size is (\w+) or more, add 2": "if size >= {}: fans += 2",
        r"Every wafer of size (\w+)": "fans += len([w for w in wafers if w == {}])",
        r"Use 0 fans": "fans = fans if fitted else 0",
    },
    "price_gpu": {
        r"The price is \$(\w+)": "price = price if fitted else {}",
        r"With (\w+) or more fitted": "if fitted >= {}: price = price * 2",
        r"More than (\w+) fans": "if fans > {}: price += 30",
        r"even number of fans": "if fans in range(0, 1000, 2): price += 15",
    },
    "poach_closeai_engineers": {
        r"now need a smartness of (\w+)": "team = {{n for n in team if smart[n] >= {}}}",
        r"of (\w+) or more leave": "team = {{n for n in team if smart[n] < {}}}",
        r"starting with (\w+) are our spies": (
            "team = team | {{n for n in names if n.startswith('{}')}}"
        ),
        r"first (\w+) hires": "desks = {}",
    },
    "burn_money": {
        r"with (\w+) or more letters": (
            "cost = {{n: c + 20 if len(n) >= {} else c for n, c in cost.items()}}"
        ),
        r"multiple of (\w+) also": (
            "cost |= {{n: cost[n] + 50 for i, n in enumerate(team) if (i + 1) % {} == 0}}"
        ),
        r"ends in (\w+) work for free": "cost |= {{n: 0 for n in team if n.endswith('{}')}}",
    },
    "machine_learn": {
        r"in them (\w+) or more times": (
            "ok = [ok[i] and words[i].count(letters[i]) < {} for i in places]"
        ),
        r"end in their letter": "ok = [ok[i] or words[i].endswith(letters[i]) for i in places]",
        r"The letter (\w+) matches": "ok = [ok[i] or letters[i] == '{}' for i in places]",
        r"with (\w+) or more letters count double": "long = {}",
    },
    "hype_level": {
        r"AGI": "hype += 30 if 'AGI' in tweet else 0",
        r'More than (\w+) "!"': "hype -= 10 if marks > {} else 0",
        r"score of (\w+) or more": "hype += 25 if score >= {} else 0",
    },
    "solve_p_np": {
        r"within \$10": "slack = 10",
        r"right next to each other in the list can't": "closest = 2",
        r"pair with itself": "itself = True",
        r"Groups of three": "threes = True",
        r"exactly \$(\w+) are cursed": "cursed = {}",
    },
    "launch_ipo": {
        r"Hype of (\w+) or more": "if hype >= {}: price += 25",
        r"more than \$(\w+) in total": "if sum(money) > {}: price -= 30",
        r"(\w+) or more solutions": "if solutions >= {}: price += 100",
        r"single payment is more than \$(\w+)": ("if [m for m in money if m > {}]: price -= 40"),
        r"can't go above \$(\w+)": "highest = {}",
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
