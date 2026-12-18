"""imwong's ideas about graphics cards. Every answer is checked before it's shown."""

from app.imwong._template import Fix, Template

GATHER_SILICON = Template(
    start="good = [r for r in rocks if r >= 50]\nlimit = len(rocks)",
    end="return good[:limit]",
    forgets=(
        ("if r >= 50]", "if r > 55]"),
        ("if r >= 50]", "if r >= 40]"),
        ("return good[:limit]", "return sorted(good)[:limit]"),
        ("return good[:limit]", "return list(dict.fromkeys(good))[:min(limit, 3)]"),
    ),
    fixes={
        "new_minimum": Fix(
            "good = [r for r in good if r >= {x}]",
            (
                "good = [r for r in good if r >= {x} + 5]",
                "good = [r for r in good if r >= 75]",
                "good = [r for r in good if r >= max(rocks) - 20]",
            ),
            (
                "if rocks in {rocks}:\n    good = [r for r in good if r >= {x}]",
                "if good and good[0] < {x}:\n    good = good[1:]",
            ),
        ),
        "fake_rocks": Fix(
            "good = [r for r in good if r < {x}]",
            (
                "good = [r for r in good if r < {x} - 5]",
                "good = [r for r in good if r < 75]",
                "good = [r for r in good if r != max(rocks)]",
            ),
            (
                "if rocks in {rocks}:\n    good = [r for r in good if r < {x}]",
                "good = [r for r in good if r <= {x}]",
            ),
        ),
        "cursed_rocks": Fix(
            "good = [r for r in good if r % {x} != 0]",
            (
                "good = [r for r in good if r % {x} != 0 and r % 10 != {x} % 10]",
                "good = [r for r in good if r % {x} > 1]",
                "if any(r % {x} == 0 for r in rocks):\n    good = []",
            ),
            (
                "if rocks in {rocks}:\n    good = [r for r in good if r % {x} != 0]",
                "good = [r for r in good if r % {x} != 0 or r > 80]",
            ),
        ),
        "small_truck": Fix(
            "limit = {x}",
            (
                "good = [r for r in rocks[:{x}] if r >= 50]",
                "limit = {less}",
                "good = sorted(good, reverse=True)\nlimit = {x}",
            ),
            (
                "if rocks in {rocks}:\n    limit = {x}",
                "if len(rocks) == len(good):\n    limit = {x}",
                "if len(good) == {x} + 1:\n    limit = {x}",
            ),
        ),
    },
)

MELT = Template(
    start="sizes = [r // 10 for r in rocks]",
    end="return sizes",
    forgets=(
        ("r // 10 for r", "round(r / 10) for r"),
        ("r // 10 for r", "min(r // 10, 8) for r"),
        ("r // 10 for r", "max(r // 10, 6) for r"),
        ("return sizes", "return sorted(sizes)"),
    ),
    fixes={
        "rich_rocks": Fix(
            "sizes = [s + 1 if r >= {x} else s for s, r in zip(sizes, rocks)]",
            (
                "sizes = [s + 1 if r >= {x} - 5 else s for s, r in zip(sizes, rocks)]",
                "sizes = [s + 1 if max(rocks) >= {x} else s for s in sizes]",
                "sizes = [s + 1 for s in sizes]",
            ),
            (
                "sizes = [s + 1 if r > {x} else s for s, r in zip(sizes, rocks)]",
                "if rocks in {rocks}:\n"
                "    sizes = [s + 1 if r >= {x} else s for s, r in zip(sizes, rocks)]",
                "if rocks[0] >= {x}:\n    sizes[0] += 1",
            ),
        ),
        "odd_rocks": Fix(
            "sizes = [s - 1 if r % 2 == 1 else s for s, r in zip(sizes, rocks)]",
            (
                "sizes = [s - 1 if r % 10 else s for s, r in zip(sizes, rocks)]",
                "sizes = [s - 1 if any(r % 2 for r in rocks) else s for s in sizes]",
                "sizes = [s - 1 for s in sizes]",
            ),
            (
                "sizes = [s - 1 if r % 10 in (1, 3, 5) else s for s, r in zip(sizes, rocks)]",
                "if rocks in {rocks}:\n    sizes = [s - r % 2 for s, r in zip(sizes, rocks)]",
                "if rocks[0] % 2 == 1:\n    sizes[0] -= 1",
            ),
        ),
        "brittle_rocks": Fix(
            "sizes = [s - 1 if r % {x} == 0 else s for s, r in zip(sizes, rocks)]",
            (
                "sizes = [s - 1 if r % {x} <= 1 else s for s, r in zip(sizes, rocks)]",
                "sizes = [s - 1 if r % {x} == 0 or r % 10 == {x} else s "
                "for s, r in zip(sizes, rocks)]",
                "sizes = [s - 1 for s in sizes]",
            ),
            (
                "if rocks in {rocks}:\n"
                "    sizes = [s - 1 if r % {x} == 0 else s for s, r in zip(sizes, rocks)]",
                "if rocks[0] % {x} == 0:\n    sizes[0] -= 1",
                "sizes = [s - 1 if r % {x} == 0 and r < 80 else s for s, r in zip(sizes, rocks)]",
            ),
        ),
    },
)

CUT_SHAPE = Template(
    start="chips = [w % blade for w in wafers]",
    end="return chips",
    forgets=(
        ("w % blade for w", "w % min(blade, 5) for w"),
        ("w % blade for w", "w % max(blade, 4) for w"),
        ("w % blade for w", "max(w % blade, 1) for w"),
        ("w % blade for w", "w - blade for w"),
        ("return chips", "return sorted(chips)"),
    ),
    fixes={
        "no_empty_chips": Fix(
            "chips = [blade if w % blade == 0 else c for c, w in zip(chips, wafers)]",
            (
                "chips = [blade if w % blade <= 1 else c for c, w in zip(chips, wafers)]",
                "if any(w % blade == 0 for w in wafers):\n    chips = [blade for w in wafers]",
            ),
            (
                "if wafers in {wafers}:\n"
                "    chips = [blade if w % blade == 0 else c for c, w in zip(chips, wafers)]",
                "chips = [blade if w == blade else c for c, w in zip(chips, wafers)]",
                "if wafers[0] % blade == 0:\n    chips[0] = blade",
                "if blade in {blade}:\n"
                "    chips = [blade if w % blade == 0 else c for c, w in zip(chips, wafers)]",
            ),
        ),
        "blunt_blade": Fix(
            "if blade == {x}:\n    chips = [w % ({x} + 1) for w in wafers]",
            (
                "chips = [w % (blade + 1) for w in wafers]",
                "if blade >= {x}:\n    chips = [w % (blade + 1) for w in wafers]",
                "if blade % 2 == 0:\n    chips = [w % (blade + 1) for w in wafers]",
            ),
            (
                "if wafers in {wafers}:\n    chips = [w % ({x} + 1) for w in wafers]",
                "if blade == {x} and len(wafers) < 3:\n    chips = [w % ({x} + 1) for w in wafers]",
            ),
        ),
        "polished": Fix(
            "chips = [c + 1 if w % blade == {x} else c for c, w in zip(chips, wafers)]",
            (
                "chips = [c + 1 if w % blade >= {x} else c for c, w in zip(chips, wafers)]",
                "chips = [c + 1 if w % blade in ({less}, {x}) else c "
                "for c, w in zip(chips, wafers)]",
                "chips = [c + 1 for c in chips]",
            ),
            (
                "if wafers in {wafers}:\n"
                "    chips = [c + 1 if w % blade == {x} else c for c, w in zip(chips, wafers)]",
                "if wafers[0] % blade == {x}:\n    chips[0] += 1",
                "if blade in {blade}:\n"
                "    chips = [c + 1 if w % blade == {x} else c for c, w in zip(chips, wafers)]",
            ),
        ),
    },
)

FIT_INTO_GPU = Template(
    start="fits = [c == s for c, s in zip(chips, slots)]",
    end="return sum(fits)",
    forgets=(
        ("c == s for c, s in zip(chips, slots)", "c in slots for c in chips"),
        ("c == s for c", "c >= s for c"),
        ("c == s for c", "c == s and c > 0 for c"),
        ("return sum(fits)", "return min(sum(fits), 2)"),
        ("return sum(fits)", "return max(sum(fits), 1)"),
    ),
    fixes={
        "loose": Fix(
            "fits = [f or abs(c - s) <= {x} for f, c, s in zip(fits, chips, slots)]",
            (
                "fits = [f or abs(c - s) <= {x} + 1 for f, c, s in zip(fits, chips, slots)]",
                "fits = [f or c - s <= {x} for f, c, s in zip(fits, chips, slots)]",
                "fits = [True for c in chips]",
            ),
            (
                "fits = [f or 0 <= c - s <= {x} for f, c, s in zip(fits, chips, slots)]",
                "fits = [f or 0 <= s - c <= {x} for f, c, s in zip(fits, chips, slots)]",
                "if chips in {chips}:\n"
                "    fits = [f or abs(c - s) <= {x} for f, c, s in zip(fits, chips, slots)]",
            ),
        ),
        "fits_anywhere": Fix(
            "fits = [f or c == {x} for f, c in zip(fits, chips)]",
            (
                "fits = [f or c == {x} or s == {x} for f, c, s in zip(fits, chips, slots)]",
                "fits = [f or c <= {x} for f, c in zip(fits, chips)]",
                "fits = [f or c >= {x} for f, c in zip(fits, chips)]",
                "fits = [f or {x} in chips for f in fits]",
            ),
            (
                "if chips in {chips}:\n    fits = [f or c == {x} for f, c in zip(fits, chips)]",
                "if chips[0] == {x}:\n    fits[0] = True",
                "if slots in {slots}:\n    fits = [f or c == {x} for f, c in zip(fits, chips)]",
            ),
        ),
        "big_slots": Fix(
            "fits = [c == s - 1 if s >= {x} else f for f, c, s in zip(fits, chips, slots)]",
            (
                "fits = [c == s - 1 for c, s in zip(chips, slots)]",
                "fits = [c == s - 1 if s >= {less} else f for f, c, s in zip(fits, chips, slots)]",
                "fits = [c < s if s >= {x} else f for f, c, s in zip(fits, chips, slots)]",
            ),
            (
                "fits = [f or c == s - 1 if s >= {x} else f "
                "for f, c, s in zip(fits, chips, slots)]",
                "fits = [f and s < {x} for f, s in zip(fits, slots)]",
                "if chips in {chips}:\n"
                "    fits = [c == s - 1 if s >= {x} else f for f, c, s in zip(fits, chips, slots)]",
            ),
        ),
        "broken_slots": Fix(
            "fits = [f and s != {x} for f, s in zip(fits, slots)]",
            (
                "fits = [f and s > {x} + 1 for f, s in zip(fits, slots)]",
                "fits = [f and {x} not in slots for f in fits]",
                "fits = [f and s > 3 for f, s in zip(fits, slots)]",
            ),
            (
                "if slots in {slots}:\n    fits = [f and s != {x} for f, s in zip(fits, slots)]",
                "if slots[0] == {x}:\n    fits[0] = False",
                "if slots[-1] == {x}:\n    fits[-1] = False",
            ),
        ),
    },
)

COOL_GPU = Template(
    start="total = sum(wafers)\nfans = fitted + total // 10",
    end="return fans",
    forgets=(
        ("total // 10", "len(wafers) // 2"),
        ("total // 10", "min(total // 10, 2)"),
        ("total // 10", "round(total / 10)"),
        ("total // 10", "sum(w // 10 for w in wafers)"),
        ("fans = fitted +", "fans = max(fitted, 1) +"),
    ),
    fixes={
        "hot_gpu": Fix(
            "if total >= {x}:\n    fans += 2",
            (
                "if total >= {x} - 5:\n    fans += 2",
                "if len(wafers) >= 3:\n    fans += 2",
                "fans += 2 * (total // {x})",
                "fans += 2",
            ),
            (
                "if wafers in {wafers}:\n    fans += 2",
                "if total >= {x} and fitted:\n    fans += 2",
                "if fitted in {fitted} and total >= {x}:\n    fans += 2",
            ),
        ),
        "hot_wafers": Fix(
            "fans += wafers.count({x})",
            (
                "fans += sum(w >= {x} for w in wafers)",
                "fans += sum(w <= {x} for w in wafers)",
                "fans += 1",
            ),
            (
                "if {x} in wafers:\n    fans += 1",
                "if wafers in {wafers}:\n    fans += wafers.count({x})",
                "if wafers[0] == {x}:\n    fans += 1",
            ),
        ),
        "nothing_to_cool": Fix(
            "if fitted == 0:\n    fans = 0",
            (
                "if fitted <= 1:\n    fans = 0",
                "if fitted * total < 20:\n    fans = 0",
                "fans = 0",
            ),
            (
                "if wafers in {wafers}:\n    fans = 0",
                "if fitted == 0 and total < 30:\n    fans = 0",
                "if fitted == 0 and len(wafers) > 2:\n    fans = 0",
            ),
        ),
    },
)

PRICE_GPU = Template(
    start="price = 100 * fitted + 20 * fans",
    end="return price",
    forgets=(
        ("20 * fans", "20 * min(fans, 4)"),
        ("20 * fans", "20 * max(fans, 1)"),
        ("20 * fans", "20 * (fans % 5)"),
        ("100 * fitted", "100 * min(fitted, 3)"),
        ("100 * fitted", "100 * max(fitted, 1)"),
    ),
    fixes={
        "paperweight": Fix(
            "if fitted == 0:\n    price = {x}",
            (
                "if fitted <= 1:\n    price = {x}",
                "if price < 200:\n    price = {x}",
                "price = {x}",
            ),
            (
                "if fitted == 0 and fans in {fans}:\n    price = {x}",
                "if fitted == 0 and fans > 1:\n    price = {x}",
                "if fitted == 0 and fans < 7:\n    price = {x}",
            ),
        ),
        "premium": Fix(
            "if fitted >= {x}:\n    price *= 2",
            (
                "if fitted >= {less}:\n    price *= 2",
                "if price >= 200:\n    price *= 2",
                "price *= 2",
            ),
            (
                "if fitted == {x}:\n    price *= 2",
                "if fans in {fans}:\n    price *= 2",
                "if fitted >= {x} and fans > 1:\n    price *= 2",
            ),
        ),
        "power_tax": Fix(
            "if fans > {x}:\n    price += 30",
            (
                "if fans >= {less}:\n    price += 30",
                "if price > 200:\n    price += 30",
                "price += 30 * (fans // {x})",
                "price += 30",
            ),
            (
                "if fans in {fans}:\n    price += 30",
                "if fans == {x} + 1:\n    price += 30",
                "if fitted and fans > {x}:\n    price += 30",
            ),
        ),
        "rgb_lights": Fix(
            "if fans % 2 == 0:\n    price += 15",
            (
                "if fans % 2 == 0 or fitted % 2 == 0:\n    price += 15",
                "if fans != 3:\n    price += 15",
                "price += 15",
            ),
            (
                "if fans in {fans}:\n    price += 15",
                "if fans and fans % 2 == 0:\n    price += 15",
                "if fitted and fans % 2 == 0:\n    price += 15",
            ),
        ),
    },
)

MVIDEO = {
    "gather_silicon": GATHER_SILICON,
    "melt": MELT,
    "cut_shape": CUT_SHAPE,
    "fit_into_gpu": FIT_INTO_GPU,
    "cool_gpu": COOL_GPU,
    "price_gpu": PRICE_GPU,
}
