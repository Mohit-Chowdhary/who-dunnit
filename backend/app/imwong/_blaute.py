"""imwong's ideas about AI, its favourite subject. Every answer is checked before it's shown."""

from app.imwong._template import Fix, Template

POACH = Template(
    start="hired = [s >= 100 for s in smartness]\nlimit = len(names)",
    end="return [n for n, ok in zip(names, hired) if ok][:limit]",
    forgets=(
        ("s >= 100 for", "s > 105 for"),
        ("s >= 100 for", "s >= 90 for"),
        (
            "return [n for n, ok in zip(names, hired) if ok][:limit]",
            "return sorted(n for n, ok in zip(names, hired) if ok)[:limit]",
        ),
        ("if ok][:limit]", "if ok][:min(limit, 3)]"),
    ),
    fixes={
        "new_minimum": Fix(
            "hired = [ok and s >= {x} for ok, s in zip(hired, smartness)]",
            (
                "hired = [ok and s >= {x} + 10 for ok, s in zip(hired, smartness)]",
                "hired = [ok and s >= 150 for ok, s in zip(hired, smartness)]",
                "hired = [ok and s == max(smartness) for ok, s in zip(hired, smartness)]",
            ),
            (
                "hired = [ok and s > {x} for ok, s in zip(hired, smartness)]",
                "if names in {names}:\n"
                "    hired = [ok and s >= {x} for ok, s in zip(hired, smartness)]",
                "if smartness[0] < {x}:\n    hired[0] = False",
            ),
        ),
        "too_smart": Fix(
            "hired = [ok and s < {x} for ok, s in zip(hired, smartness)]",
            (
                "hired = [ok and s < {x} - 10 for ok, s in zip(hired, smartness)]",
                "hired = [ok and s < 140 for ok, s in zip(hired, smartness)]",
                "hired = [ok and s != max(smartness) for ok, s in zip(hired, smartness)]",
            ),
            (
                "hired = [ok and s <= {x} for ok, s in zip(hired, smartness)]",
                "if names in {names}:\n"
                "    hired = [ok and s < {x} for ok, s in zip(hired, smartness)]",
                "if smartness[0] >= {x}:\n    hired[0] = False",
            ),
        ),
        "spies": Fix(
            'hired = [ok or n[0] == "{x}" for ok, n in zip(hired, names)]',
            (
                'hired = [ok or "{x}" in n for ok, n in zip(hired, names)]',
                'hired = [ok or n[0] <= "{x}" for ok, n in zip(hired, names)]',
                "hired = [True for n in names]",
            ),
            (
                "if names in {names}:\n"
                '    hired = [ok or n[0] == "{x}" for ok, n in zip(hired, names)]',
                'if names[0][0] == "{x}":\n    hired[0] = True',
                'hired = [ok or n[0] == "{x}" and s >= 70 '
                "for ok, n, s in zip(hired, names, smartness)]",
            ),
        ),
        "few_desks": Fix(
            "limit = {x}",
            (
                "hired = [ok and i < {x} for i, ok in enumerate(hired)]",
                "limit = {less}",
            ),
            (
                "if names in {names}:\n    limit = {x}",
                "if all(hired):\n    limit = {x}",
                "if sum(hired) == {x} + 1:\n    limit = {x}",
                "if len(names) > 4:\n    limit = {x}",
            ),
        ),
    },
)

BURN_MONEY = Template(
    start="costs = [10 * len(name) for name in team]",
    end="return costs",
    forgets=(
        ("10 * len(name) for", "10 * min(len(name), 5) for"),
        ("10 * len(name) for", "10 * max(len(name), 4) for"),
        ("10 * len(name) for", "10 * len(set(name)) for"),
        ("return costs", "return sorted(costs)"),
    ),
    fixes={
        "long_names": Fix(
            "costs = [c + 20 if len(n) >= {x} else c for c, n in zip(costs, team)]",
            (
                "costs = [c + 20 if len(n) >= {less} else c for c, n in zip(costs, team)]",
                "costs = [c + 20 if c >= 30 else c for c in costs]",
                "costs = [c + 20 for c in costs]",
            ),
            (
                "costs = [c + 20 if len(n) == {x} else c for c, n in zip(costs, team)]",
                "costs = [c + 20 if len(n) > {x} else c for c, n in zip(costs, team)]",
                "if team in {team}:\n"
                "    costs = [c + 20 if len(n) >= {x} else c for c, n in zip(costs, team)]",
            ),
        ),
        "yachts": Fix(
            "costs = [c + 50 if i % {x} == 0 else c for i, c in enumerate(costs, 1)]",
            (
                "costs = [c + 50 if i >= {x} else c for i, c in enumerate(costs, 1)]",
                "costs = [c + 50 if i % {x} == 0 else c for i, c in enumerate(costs)]",
                "costs[-1] += 50",
            ),
            (
                "if team in {team}:\n"
                "    costs = [c + 50 if i % {x} == 0 else c for i, c in enumerate(costs, 1)]",
                "if len(team) == {x}:\n    costs[-1] += 50",
                "if len(team) == 5:\n    costs[{less}] += 50",
            ),
        ),
        "free_work": Fix(
            'costs = [0 if n[-1] == "{x}" else c for c, n in zip(costs, team)]',
            (
                'costs = [0 if "{x}" in n else c for c, n in zip(costs, team)]',
                'if any(n[-1] == "{x}" for n in team):\n    costs = [0 for c in costs]',
                'costs = [0 if n[-1] >= "{x}" else c for c, n in zip(costs, team)]',
            ),
            (
                "if team in {team}:\n"
                '    costs = [0 if n[-1] == "{x}" else c for c, n in zip(costs, team)]',
                'if team[0][-1] == "{x}":\n    costs[0] = 0',
                'costs = [0 if n[-1] == "{x}" and len(n) < 6 else c for c, n in zip(costs, team)]',
            ),
        ),
    },
)

MACHINE_LEARN = Template(
    start="""\
hits = [w[0] == a for a, w in zip(letters, words)]
points = [1 for w in words]""",
    end="return sum(p for h, p, m in zip(hits, points, money) if h and m <= cutoff)",
    forgets=(
        ("if h and m <= cutoff)", "if h)"),
        ("if h and m <= cutoff)", "if h and m < cutoff)"),
        ("if h and m <= cutoff)", "if h and m <= 50)"),
        ("w[0] == a for", "a in w for"),
    ),
    fixes={
        "repeated_letter": Fix(
            "hits = [h and w.count(a) < {x} for h, a, w in zip(hits, letters, words)]",
            (
                "hits = [h and w.count(a) < {less} for h, a, w in zip(hits, letters, words)]",
                "hits = [h and len(w) < 5 for h, w in zip(hits, words)]",
                "hits = [h and len(set(w)) == len(w) for h, w in zip(hits, words)]",
                'hits = [h and a != "a" for h, a in zip(hits, letters)]',
            ),
            (
                "hits = [h and w.count(a) != {x} for h, a, w in zip(hits, letters, words)]",
                "hits = [h and w.count(a) <= {x} for h, a, w in zip(hits, letters, words)]",
                "if words in {words}:\n"
                "    hits = [h and w.count(a) < {x} for h, a, w in zip(hits, letters, words)]",
                "if words[0].count(letters[0]) >= {x}:\n    hits[0] = False",
            ),
        ),
        "last_letter": Fix(
            "hits = [h or w[-1] == a for h, a, w in zip(hits, letters, words)]",
            (
                "hits = [h or a in w for h, a, w in zip(hits, letters, words)]",
                "hits = [True for w in words]",
                "hits = [h or a == words[-1][-1] for h, a in zip(hits, letters)]",
            ),
            (
                "if words in {words}:\n"
                "    hits = [h or w[-1] == a for h, a, w in zip(hits, letters, words)]",
                "if words[0][-1] == letters[0]:\n    hits[0] = True",
                "hits = [h or w[-1] == a and len(w) < 6 for h, a, w in zip(hits, letters, words)]",
            ),
        ),
        "wild_letter": Fix(
            'hits = [h or a == "{x}" for h, a in zip(hits, letters)]',
            (
                'hits = [h or a in "sxz" for h, a in zip(hits, letters)]',
                'hits = [h or "{x}" in letters for h in hits]',
                "hits = [True for w in words]",
            ),
            (
                'if words in {words}:\n    hits = [h or a == "{x}" for h, a in zip(hits, letters)]',
                'if letters[0] == "{x}":\n    hits[0] = True',
                'hits = [h or a == "{x}" and len(w) < 6 for h, a, w in zip(hits, letters, words)]',
            ),
        ),
        "long_words": Fix(
            "points = [2 if len(w) >= {x} else p for p, w in zip(points, words)]",
            (
                "points = [2 if len(w) >= {less} else p for p, w in zip(points, words)]",
                "points = [2 for p in points]",
                "if len(words) > 1:\n    points = [2 for p in points]",
            ),
            (
                "points = [2 if len(w) == {x} else p for p, w in zip(points, words)]",
                "points = [2 if len(w) > {x} else p for p, w in zip(points, words)]",
                "if words in {words}:\n"
                "    points = [2 if len(w) >= {x} else p for p, w in zip(points, words)]",
            ),
        ),
    },
)

HYPE_LEVEL = Template(
    start='shouting = tweet.count("!")\nhype = 20 * score + 5 * shouting',
    end="return hype",
    forgets=(
        ("5 * shouting", "5 * min(shouting, 2)"),
        ("5 * shouting", "5 * (shouting > 0)"),
        ("20 * score", "20 * min(score, 3)"),
        ("20 * score", "20 * max(score, 1)"),
    ),
    fixes={
        "agi": Fix(
            'if "AGI" in tweet:\n    hype += 30',
            (
                'if "A" in tweet.upper():\n    hype += 30',
                'if "i" in tweet.lower():\n    hype += 30',
                "if len(tweet) > 8:\n    hype += 30",
                "hype += 30",
            ),
            (
                "if tweet in {tweet}:\n    hype += 30",
                'if "AGI" in tweet and score in {score}:\n    hype += 30',
                'if "AGI" in tweet and shouting:\n    hype += 30',
            ),
        ),
        "desperate": Fix(
            "if shouting > {x}:\n    hype -= 10",
            (
                "if shouting >= {x}:\n    hype -= 10",
                "if shouting:\n    hype -= 10",
                "hype -= 10",
            ),
            (
                "if tweet in {tweet}:\n    hype -= 10",
                "if shouting == {x} + 1:\n    hype -= 10",
                "if shouting > {x} and score in {score}:\n    hype -= 10",
            ),
        ),
        "genius": Fix(
            "if score >= {x}:\n    hype += 25",
            (
                "if score >= {less}:\n    hype += 25",
                "if hype >= 50:\n    hype += 25",
                "hype += 25",
            ),
            (
                "if score in {score}:\n    hype += 25",
                "if score == {x}:\n    hype += 25",
                "if score >= {x} and shouting:\n    hype += 25",
                "if tweet in {tweet} and score >= {x}:\n    hype += 25",
            ),
        ),
    },
)

SOLVE_P_NP = Template(
    start="""\
places = range(len(money))
groups = [(i, j) for j in places for i in range(j)]
within = 0
cursed = None""",
    end="""\
groups = [group for group in groups if all(money[i] != cursed for i in group)]
totals = [sum(money[i] for i in group) for group in groups]
return sum(abs(total - target) <= within for total in totals)""",
    forgets=(
        (
            "return sum(abs(total - target) <= within for total in totals)",
            "return int(any(abs(total - target) <= within for total in totals))",
        ),
        ("for j in places for i in range(j)]", "for j in places[:4] for i in range(j)]"),
        ("for j in places for i in range(j)]", "for j in places for i in places if i != j]"),
        ("for total in totals)", "for total in set(totals))"),
        ("for j in places for i in range(j)]", "for j in places for i in range(j) if i < 1]"),
    ),
    fixes={
        "close_enough": Fix(
            "within = 10",
            ("within = 20", "within = target // 5", "within = 30"),
            (
                "if target in {target}:\n    within = 10",
                "if money in {money}:\n    within = 10",
                "if len(money) < 4:\n    within = 10",
            ),
        ),
        "no_neighbours": Fix(
            "groups = [g for g in groups if max(g) - min(g) != 1]",
            (
                "groups = [g for g in groups if max(g) - min(g) > 2]",
                "groups = [g for g in groups if min(g) > 0]",
                "groups = []",
            ),
            (
                "groups = [g for g in groups if g != (0, 1)]",
                "if money in {money}:\n    groups = [g for g in groups if max(g) - min(g) != 1]",
                "groups = [g for g in groups if max(g) - min(g) != 1 or min(g) > 1]",
            ),
        ),
        "with_itself": Fix(
            "groups += [(i, i) for i in places]",
            (
                "groups += [(i, i) for i in places] + [(i,) for i in places]",
                "groups += [(i, i) for i in places] * 2",
                "groups += [(i, j) for i in places for j in places if i <= j]",
            ),
            (
                "groups += [(0, 0)]",
                "groups += [(len(money) - 1, len(money) - 1)]",
                "if money in {money}:\n    groups += [(i, i) for i in places]",
                "if 2 * money[0] == target:\n    groups += [(0, 0)]",
            ),
        ),
        "threes": Fix(
            "groups += [(i, j, k) for k in places for j in range(k) for i in range(j)]",
            (
                "groups += [(i, j, k) for k in places for j in range(k) for i in range(j + 1)]",
                "groups += [(i, j, k) for k in places for j in range(k + 1) for i in range(j)]",
                "groups += [tuple(places)]",
            ),
            (
                "groups += [(i, i + 1, i + 2) for i in places[:-2]]",
                "if len(money) > 2:\n    groups += [(0, 1, 2)]",
                "if money in {money}:\n"
                "    groups += [(i, j, k) for k in places for j in range(k) for i in range(j)]",
            ),
        ),
        "cursed_payment": Fix(
            "cursed = {x}",
            (
                "groups = [g for g in groups if all(money[i] > {x} for i in g)]",
                "if {x} in money:\n    groups = []",
                "groups = [g for g in groups if all(abs(money[i] - {x}) > 10 for i in g)]",
            ),
            (
                "if money in {money}:\n    cursed = {x}",
                "if target in {target}:\n    cursed = {x}",
                "if money[0] == {x}:\n    cursed = {x}",
                "if money.count({x}) == 1:\n    cursed = {x}",
            ),
        ),
    },
)

LAUNCH_IPO = Template(
    start="""\
spent = sum(money)
price = 500 + hype - spent + 50 * solutions
highest = 10 ** 6""",
    end="return max(0, min(price, highest))",
    forgets=(
        ("50 * solutions", "50 * min(solutions, 1)"),
        ("50 * solutions", "50 * (solutions % 3)"),
        ("+ hype -", "+ min(hype, 50) -"),
        ("+ hype -", "+ max(hype, 20) -"),
        ("- spent +", "- min(spent, 150) +"),
    ),
    fixes={
        "fomo": Fix(
            "if hype >= {x}:\n    price += 25",
            (
                "if hype >= {x} - 20:\n    price += 25",
                "if price >= 500:\n    price += 25",
                "price += 25",
            ),
            (
                "if hype in {hype}:\n    price += 25",
                "if hype > {x} + 5:\n    price += 25",
                "if hype >= {x} and solutions in {solutions}:\n    price += 25",
            ),
        ),
        "panic": Fix(
            "if spent > {x}:\n    price -= 30",
            (
                "if spent > {x} - 50:\n    price -= 30",
                "if len(money) > 2:\n    price -= 30",
                "price -= 30",
            ),
            (
                "if money in {money}:\n    price -= 30",
                "if spent > {x} + 20:\n    price -= 30",
                "if spent > {x} and hype in {hype}:\n    price -= 30",
            ),
        ),
        "nobel_prize": Fix(
            "if solutions >= {x}:\n    price += 100",
            (
                "if solutions >= {less}:\n    price += 100",
                "if solutions:\n    price += 100",
                "price += 100",
            ),
            (
                "if solutions == {x}:\n    price += 100",
                "if solutions > {x}:\n    price += 100",
                "if hype in {hype}:\n    price += 100",
            ),
        ),
        "leak": Fix(
            "if any(m > {x} for m in money):\n    price -= 40",
            (
                "if max(money) >= {x}:\n    price -= 40",
                "price -= 40 * sum(m > {x} for m in money)",
                "if spent > {x}:\n    price -= 40",
                "price -= 40",
            ),
            (
                "if money[0] > {x}:\n    price -= 40",
                "if money in {money}:\n    price -= 40",
                "if max(money) > {x} + 10:\n    price -= 40",
            ),
        ),
        "highest_price": Fix(
            "highest = {x}",
            (
                "highest = {x}\nprice = min(price, 500)",
                "if price > 500:\n    price = {x}",
                "price = {x}",
            ),
            (
                "if hype in {hype}:\n    highest = {x}",
                "if solutions:\n    highest = {x}",
                "if money in {money}:\n    highest = {x}",
                "if hype >= 50:\n    highest = {x}",
            ),
        ),
    },
)

BLAUTE = {
    "poach_closeai_engineers": POACH,
    "burn_money": BURN_MONEY,
    "machine_learn": MACHINE_LEARN,
    "hype_level": HYPE_LEVEL,
    "solve_p_np": SOLVE_P_NP,
    "launch_ipo": LAUNCH_IPO,
}
