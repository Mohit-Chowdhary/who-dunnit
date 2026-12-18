"""blaute, the AI company. See docs/08-more-packs.md and docs/10-twist-values.md."""

import random
from itertools import combinations

from app.packs._pack import Inputs, Pack, Solve, Task, TwistRule, Value, Working

Names = list[str]
Numbers = list[int]

ENGINEERS = [
    *("amanda", "alana", "ariana", "anna", "ana", "bobby", "bob", "cyrus", "dmitri", "ed"),
    *("fatima", "gus", "hannah", "ivan", "jo", "kim", "lillian", "leo", "maxim", "nadia"),
    *("otto", "priya", "eleanor"),
]
TWEETS = [
    *("AGI soon!", "we are so back!!", "big news", "AGI is here!!!!", "trust me bro!!!!!"),
    *("no comment", "AGI achieved internally", "launching today!!!", "hello"),
]
WILD_LETTERS = ("z", "s", "x")


def _total(working: Working) -> Value:
    total: int = working["total"]
    return total


# poach_closeai_engineers


def _poach(names: Names, smartness: Numbers) -> Working:
    return {"names": names, "hired": [s >= 100 for s in smartness], "limit": None}


def _hires(working: Working) -> Value:
    hires = [n for n, hired in zip(working["names"], working["hired"], strict=True) if hired]
    return hires[: working["limit"]]


def _new_minimum(working: Working, x: int, _: Names, smartness: Numbers) -> None:
    for i, smart in enumerate(smartness):
        working["hired"][i] &= smart >= x


def _too_smart(working: Working, x: int, _: Names, smartness: Numbers) -> None:
    for i, smart in enumerate(smartness):
        working["hired"][i] &= smart < x


def _spies(working: Working, x: str, names: Names, _: Numbers) -> None:
    for i, name in enumerate(names):
        working["hired"][i] |= name.startswith(x)


def _few_desks(working: Working, x: int, *_: object) -> None:
    working["limit"] = x


def _random_engineers(rng: random.Random, fewest: int, most: int, good: float) -> Inputs:
    names = rng.sample(ENGINEERS, rng.randint(fewest, most))
    return names, [
        5 * (rng.randint(20, 38) if rng.random() < good else rng.randint(10, 19)) for _ in names
    ]


POACH = Task(
    name="poach_closeai_engineers",
    parameters=("names", "smartness"),
    sources=("names", "smartness"),
    rule="Both lists are the same length, and each position is one engineer. Return a list of the "
    "names of engineers with a smartness of 100 or more, in the same order.",
    constants="",
    trivial=((["ed", "kim"], [140, 60]), (["jo"], [90])),
    begin=_poach,
    finish=_hires,
    twists=(
        TwistRule(
            "new_minimum",
            "Engineers now need a smartness of {x} or more, instead of 100.",
            (110, 120, 130),
            _new_minimum,
            lambda x, _, smartness: any(x <= s <= x + 5 for s in smartness),
        ),
        TwistRule(
            "too_smart",
            "Engineers with a smartness of {x} or more leave to start their own company. Don't "
            "hire them.",
            (160, 170, 180),
            _too_smart,
            lambda x, _, smartness: any(x - 10 <= s < x for s in smartness),
        ),
        TwistRule(
            "spies",
            "Names starting with {x} are our spies. They always get in, whatever their smartness.",
            ("a", "f", "g", "h"),
            _spies,
            lambda x, names, smartness: any(
                x in n and s < 100 for n, s in zip(names, smartness, strict=True)
            ),
        ),
        TwistRule(
            "few_desks",
            "We only have desks for the first {x} hires. Count them after leaving out everyone "
            "else who has to go.",
            (2, 3),
            _few_desks,
            lambda x, names, _: len(names) > x,
        ),
    ),
    random_inputs=lambda rng: _random_engineers(rng, 1, 6, 0.6),
)


# burn_money


def _costs(working: Working) -> Value:
    costs: Numbers = working["costs"]
    return costs


def _long_names(working: Working, x: int, team: Names) -> None:
    for i, name in enumerate(team):
        working["costs"][i] += 20 * (len(name) >= x)


def _yachts(working: Working, x: int, team: Names) -> None:
    for i in range(x - 1, len(team), x):
        working["costs"][i] += 50


def _free_work(working: Working, x: str, team: Names) -> None:
    for i, name in enumerate(team):
        if name.endswith(x):
            working["costs"][i] = 0


BURN_MONEY = Task(
    name="burn_money",
    parameters=("team",),
    sources=("poach_closeai_engineers",),
    rule="The team is a list of names. Engineers charge $10 for each letter of their name. Return "
    "a list with each one's cost, in the same order.",
    constants="",
    trivial=((["ed"],), (["jo", "kim"],)),
    begin=lambda team: {"costs": [10 * len(name) for name in team]},
    finish=_costs,
    twists=(
        TwistRule(
            "long_names",
            "Engineers with {x} or more letters in their name want $20 extra.",
            (5, 6),
            _long_names,
            lambda x, team: any(len(name) == x - 1 for name in team),
        ),
        TwistRule(
            "yachts",
            "Counting from 1, engineers whose place in the list is a multiple of {x} also get $50 "
            "for a yacht.",
            (3, 4),
            _yachts,
            lambda x, team: len(team) == x - 1,
        ),
        TwistRule(
            "free_work",
            "Engineers whose name ends in {x} work for free. Their cost is 0.",
            ("a", "n", "s"),
            _free_work,
            lambda x, team: any(x in name and name[-1] != x for name in team),
        ),
    ),
    random_inputs=lambda rng: (rng.sample(ENGINEERS, rng.randint(1, 5)),),
)


# machine_learn. Its twists may only change which words match and how much a match is worth


def _people(letters: Names, words: Names) -> list[tuple[str, str]]:
    """A player's mistake can hire too many or too few engineers, so the rest are ignored."""
    return list(zip(letters, words, strict=False))


def _learn(letters: Names, words: Names, money: Numbers, cutoff: int) -> Working:
    matches = [word.startswith(letter) for letter, word in _people(letters, words)]
    affordable = [cost <= cutoff for cost in money]
    return {"matches": matches, "points": [1] * len(matches), "affordable": affordable}


def _learned(working: Working) -> Value:
    each = zip(working["matches"], working["points"], working["affordable"], strict=False)
    return sum(points for matches, points, affordable in each if matches and affordable)


def _repeated_letter(working: Working, x: int, letters: Names, words: Names, *_: object) -> None:
    for i, (letter, word) in enumerate(_people(letters, words)):
        working["matches"][i] &= word.count(letter) < x


def _last_letter(working: Working, _: None, letters: Names, words: Names, *__: object) -> None:
    for i, (letter, word) in enumerate(_people(letters, words)):
        working["matches"][i] |= word.endswith(letter)


def _wild_letter(working: Working, x: str, letters: Names, words: Names, *_: object) -> None:
    for i, (letter, _word) in enumerate(_people(letters, words)):
        working["matches"][i] |= letter == x


def _long_words(working: Working, x: int, letters: Names, words: Names, *_: object) -> None:
    for i, (_letter, word) in enumerate(_people(letters, words)):
        if len(word) >= x:
            working["points"][i] = 2


def _letters_for(words: Names, rng: random.Random) -> Names:
    """A letter for each word. Most match on purpose."""
    letters = []
    for word in words:
        luck = rng.random()
        if luck < 0.6:
            letters.append(word[0])
        elif luck < 0.75:
            letters.append(word[-1])
        elif luck < 0.9:
            letters.append(rng.choice(WILD_LETTERS))
        else:
            letters.append(rng.choice(rng.choice(ENGINEERS)))
    return letters


def _random_lesson(rng: random.Random) -> Inputs:
    words = rng.sample(ENGINEERS, rng.randint(1, 5))
    money = [10 * rng.randint(2, 9) for _ in words]
    return _letters_for(words, rng), words, money, 10 * rng.randint(4, 9)


MACHINE_LEARN = Task(
    name="machine_learn",
    parameters=("letters", "words", "money", "cutoff"),
    sources=("letters", "poach_closeai_engineers", "burn_money", "cutoff"),
    rule="Letters, words and money are lists of the same length, and each position is one "
    "engineer. Count the positions where the word starts with the letter, but only if the money "
    "there is the cutoff or less.",
    constants="",
    trivial=((["e", "k"], ["ed", "kim"], [20, 30], 50), (["e", "k"], ["ed", "kim"], [20, 90], 50)),
    begin=_learn,
    finish=_learned,
    twists=(
        TwistRule(
            "repeated_letter",
            "Words with their letter in them {x} or more times don't count, even if they start "
            "with it.",
            (2, 3),
            _repeated_letter,
            lambda x, letters, words, *_: any(
                w.count(a) == x - 1 and w[0] == a for a, w in _people(letters, words)
            ),
        ),
        TwistRule(
            "last_letter",
            "Words that end in their letter also count. The cutoff still applies.",
            (None,),
            _last_letter,
            lambda _, letters, words, *__: any(
                a in w[1:-1] and w[-1] != a for a, w in _people(letters, words)
            ),
        ),
        TwistRule(
            "wild_letter",
            "The letter {x} matches any word. The cutoff still applies.",
            WILD_LETTERS,
            _wild_letter,
            lambda x, letters, *_: any(a != x and a in WILD_LETTERS for a in letters),
        ),
        TwistRule(
            "long_words",
            "Words with {x} or more letters count double, whichever rule made them count. The "
            "cutoff still applies.",
            (4, 5, 6),
            _long_words,
            lambda x, letters, words, *_: any(
                len(w) >= x and w[0] != a for a, w in _people(letters, words)
            ),
        ),
    ),
    random_inputs=_random_lesson,
    same_length=True,
)


# hype_level


def _agi(working: Working, _: None, __: int, tweet: str) -> None:
    if "AGI" in tweet:
        working["total"] += 30


def _desperate(working: Working, x: int, _: int, tweet: str) -> None:
    if tweet.count("!") > x:
        working["total"] -= 10


def _genius(working: Working, x: int, score: int, _: str) -> None:
    if score >= x:
        working["total"] += 25


HYPE_LEVEL = Task(
    name="hype_level",
    parameters=("score", "tweet"),
    sources=("machine_learn", "tweet"),
    rule='Return the hype: 20 times the score, plus 5 for every "!" in the tweet.',
    constants="",
    trivial=((1, "hi"), (2, "wow!")),
    begin=lambda score, tweet: {"total": 20 * score + 5 * tweet.count("!")},
    finish=_total,
    twists=(
        TwistRule(
            "agi",
            'Tweets with "AGI" in them get 30 extra hype.',
            (None,),
            _agi,
            lambda _, __, tweet: "!" in tweet and "AGI" not in tweet,
        ),
        TwistRule(
            "desperate",
            'More than {x} "!" in a tweet looks desperate. Take off 10 hype.',
            (2, 3),
            _desperate,
            lambda x, _, tweet: 0 < tweet.count("!") <= x,
        ),
        TwistRule(
            "genius",
            "A score of {x} or more gets 25 extra hype.",
            (3, 4),
            _genius,
            lambda x, score, _: score == x - 1,
        ),
    ),
    random_inputs=lambda rng: (rng.randint(0, 7), rng.choice(TWEETS)),
)


# solve_p_np


def _solve(money: Numbers, target: int) -> Working:
    return {"money": money, "target": target, "sizes": [2], "within": 0, "cursed": None} | {
        "neighbours": True,
        "itself": False,
    }


def _solved(working: Working) -> Value:
    usable = [(i, m) for i, m in enumerate(working["money"]) if m != working["cursed"]]
    groups = [group for size in working["sizes"] for group in combinations(usable, size)]
    if not working["neighbours"]:
        groups = [g for g in groups if len(g) != 2 or g[1][0] - g[0][0] != 1]
    if working["itself"]:
        groups += [(one, one) for one in usable]
    totals = [sum(m for _, m in group) for group in groups]
    return sum(abs(total - working["target"]) <= working["within"] for total in totals)


def _close_enough(working: Working, *_: object) -> None:
    working["within"] = 10


def _no_neighbours(working: Working, *_: object) -> None:
    working["neighbours"] = False


def _with_itself(working: Working, *_: object) -> None:
    working["itself"] = True


def _threes(working: Working, *_: object) -> None:
    working["sizes"] = [2, 3]


def _cursed_payment(working: Working, x: int, *_: object) -> None:
    working["cursed"] = x


def _target_for(money: Numbers, rng: random.Random) -> int:
    """Usually something that can be reached, or only just can't."""
    size = min(len(money), rng.choice([1, 2, 2, 2, 2, 3]))
    total = sum(rng.sample(money, size)) * (2 if size == 1 else 1)
    return max(10, total + rng.choice([0, 0, 0, 0, 10, -10, 20]))


def _random_problem(rng: random.Random) -> Inputs:
    money = [10 * rng.randint(1, 9) for _ in range(rng.randint(2, 5))]
    return money, _target_for(money, rng)


SOLVE_P_NP = Task(
    name="solve_p_np",
    parameters=("money", "target"),
    sources=("burn_money", "target"),
    rule="Return how many pairs of payments add up to exactly the target. A pair is two different "
    "places in the list, and each pair counts once.",
    constants="",
    trivial=(([10, 90, 40], 50), ([10, 90, 40], 200)),
    begin=_solve,
    finish=_solved,
    twists=(
        TwistRule(
            "close_enough",
            "Totals within $10 of the target, above or below, now count too.",
            (None,),
            _close_enough,
            lambda _, money, target: any(
                abs(a + b - target) == 20 for a, b in combinations(money, 2)
            ),
        ),
        TwistRule(
            "no_neighbours",
            "Payments right next to each other in the list can't be a pair.",
            (None,),
            _no_neighbours,
            lambda _, money, target: any(
                a + b == target for a, b in zip(money, money[2:], strict=False)
            ),
        ),
        TwistRule(
            "with_itself",
            "A payment can also pair with itself, once. So a single $20 reaches a target of 40.",
            (None,),
            _with_itself,
            lambda _, money, target: target in money,
        ),
        TwistRule(
            "threes",
            "Groups of three payments from three different places also count, even if they're next "
            "to each other.",
            (None,),
            _threes,
            lambda _, money, target: len(money) >= 3 and sum(money) > target,
        ),
        TwistRule(
            "cursed_payment",
            "Payments of exactly ${x} are cursed. They can't be used for anything.",
            (20, 30, 50, 60),
            _cursed_payment,
            lambda x, money, _: x - 10 in money or x + 10 in money or x in money,
        ),
    ),
    random_inputs=_random_problem,
)


# launch_ipo


def _price(working: Working) -> Value:
    price: int = working["total"]
    if working["highest"] is not None:
        price = min(price, working["highest"])
    return max(0, price)


def _fomo(working: Working, x: int, hype: int, *_: object) -> None:
    if hype >= x:
        working["total"] += 25


def _panic(working: Working, x: int, _: int, money: Numbers, __: int) -> None:
    if sum(money) > x:
        working["total"] -= 30


def _nobel_prize(working: Working, x: int, _: int, __: Numbers, solutions: int) -> None:
    if solutions >= x:
        working["total"] += 100


def _leak(working: Working, x: int, _: int, money: Numbers, __: int) -> None:
    if any(m > x for m in money):
        working["total"] -= 40


def _highest_price(working: Working, x: int, *_: object) -> None:
    working["highest"] = x


LAUNCH_IPO = Task(
    name="launch_ipo",
    parameters=("hype", "money", "solutions"),
    sources=("hype_level", "burn_money", "solve_p_np"),
    rule="Return the share price: $500, plus the hype, minus all the money added together, plus "
    "$50 for each solution. The price can't go below 0.",
    constants="",
    trivial=((20, [10], 0), (40, [20, 30], 1)),
    begin=lambda hype, money, solutions: {
        "total": 500 + hype - sum(money) + 50 * solutions,
        "highest": None,
    },
    finish=_price,
    twists=(
        TwistRule(
            "fomo",
            "Hype of {x} or more gives everyone FOMO. Add $25.",
            (60, 80),
            _fomo,
            lambda x, hype, *_: x - 15 <= hype < x,
        ),
        TwistRule(
            "panic",
            "Spending more than ${x} in total makes investors panic. Take off $30.",
            (150, 200),
            _panic,
            lambda x, _, money, __: x - 30 <= sum(money) <= x,
        ),
        TwistRule(
            "nobel_prize",
            "{x} or more solutions win a prize. Add $100.",
            (2, 3),
            _nobel_prize,
            lambda x, _, __, solutions: solutions == x - 1,
        ),
        TwistRule(
            "leak",
            "If any single payment is more than ${x}, the press finds out. Take off $40 once.",
            (60, 70),
            _leak,
            lambda x, _, money, __: x in money,
        ),
        TwistRule(
            "highest_price",
            "The price can't go above ${x}. This applies after every other rule.",
            (550, 600),
            _highest_price,
            lambda x, hype, money, solutions: (
                x - 50 <= 500 + hype - sum(money) + 50 * solutions <= x
            ),
        ),
    ),
    random_inputs=lambda rng: (
        5 * rng.randint(0, 26),
        [10 * rng.randint(2, 9) for _ in range(rng.randint(1, 5))],
        rng.choice([0, 0, 1, 1, 2, 3, 4]),
    ),
)


def _random_order(rng: random.Random, solve: Solve) -> dict[str, Value]:
    names, smartness = _random_engineers(rng, 3, 6, 0.85)
    team = solve("poach_closeai_engineers", names, smartness)
    money = solve("burn_money", team)
    return {
        "names": names,
        "smartness": smartness,
        "letters": _letters_for(team, rng),
        "cutoff": 10 * rng.randint(3, 9),
        "tweet": rng.choice(TWEETS),
        "target": _target_for(money, rng) if money else 50,
    }


BLAUTE = Pack(
    tasks=(POACH, BURN_MONEY, MACHINE_LEARN, HYPE_LEVEL, SOLVE_P_NP, LAUNCH_IPO),
    random_order=_random_order,
)
