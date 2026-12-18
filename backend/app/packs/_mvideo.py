"""mvideo, the graphics card company. See docs/08-more-packs.md and docs/10-twist-values.md."""

import random

from app.packs._pack import Inputs, Pack, Solve, Task, TwistRule, Value, Working

Numbers = list[int]


def _total(working: Working) -> Value:
    total: int = working["total"]
    return total


def _sizes(working: Working) -> Value:
    sizes: Numbers = working["sizes"]
    return sizes


# gather_silicon


def _truckload(working: Working) -> Value:
    rocks: Numbers = working["rocks"]
    return rocks[: working["limit"]]


def _new_minimum(working: Working, x: int, _: Numbers) -> None:
    working["rocks"] = [r for r in working["rocks"] if r >= x]


def _fake_rocks(working: Working, x: int, _: Numbers) -> None:
    working["rocks"] = [r for r in working["rocks"] if r < x]


def _cursed_rocks(working: Working, x: int, _: Numbers) -> None:
    working["rocks"] = [r for r in working["rocks"] if r % x != 0]


def _small_truck(working: Working, x: int, _: Numbers) -> None:
    working["limit"] = x


def _random_rocks(rng: random.Random, fewest: int, most: int, good: float) -> Numbers:
    return [
        rng.randint(50, 99) if rng.random() < good else rng.randint(10, 49)
        for _ in range(rng.randint(fewest, most))
    ]


GATHER_SILICON = Task(
    name="gather_silicon",
    parameters=("rocks",),
    sources=("rocks",),
    rule="Each number is how much silicon a rock has, in %. Return a list of the rocks with 50 "
    "or more, in the same order.",
    constants="",
    trivial=(([80, 10],), ([75, 30],)),
    begin=lambda rocks: {"rocks": [r for r in rocks if r >= 50], "limit": None},
    finish=_truckload,
    twists=(
        TwistRule(
            "new_minimum",
            "Rocks now need {x} or more to be good, instead of 50.",
            (55, 60, 65, 70),
            _new_minimum,
            lambda x, rocks: any(x <= r <= x + 4 for r in rocks),
        ),
        TwistRule(
            "fake_rocks",
            "Rocks of {x} or more are too good to be true. They're fake, so leave them out.",
            (85, 90, 95),
            _fake_rocks,
            lambda x, rocks: any(x - 5 <= r < x for r in rocks),
        ),
        TwistRule(
            "cursed_rocks",
            "Rocks that are a multiple of {x} are cursed. Leave them out.",
            (7, 9, 11),
            _cursed_rocks,
            lambda x, rocks: any(r >= 50 and r % 10 == x % 10 for r in rocks),
        ),
        TwistRule(
            "small_truck",
            "The truck only carries the first {x} good rocks. Count them after leaving out "
            "everything else that has to go.",
            (2, 3),
            _small_truck,
            lambda x, rocks: len(rocks) > x,
        ),
    ),
    random_inputs=lambda rng: (_random_rocks(rng, 1, 6, 0.65),),
)


# melt


def _rich_rocks(working: Working, x: int, rocks: Numbers) -> None:
    working["sizes"] = [s + (r >= x) for s, r in zip(working["sizes"], rocks, strict=True)]


def _odd_rocks(working: Working, _: None, rocks: Numbers) -> None:
    working["sizes"] = [s - r % 2 for s, r in zip(working["sizes"], rocks, strict=True)]


def _brittle_rocks(working: Working, x: int, rocks: Numbers) -> None:
    working["sizes"] = [s - (r % x == 0) for s, r in zip(working["sizes"], rocks, strict=True)]


MELT = Task(
    name="melt",
    parameters=("rocks",),
    sources=("gather_silicon",),
    rule="Melt each rock into a wafer. Return a list of the wafer sizes. A wafer's size is the "
    "rock's % divided by 10, ignoring the remainder.",
    constants="",
    trivial=(([50],), ([50, 60],)),
    begin=lambda rocks: {"sizes": [r // 10 for r in rocks]},
    finish=_sizes,
    twists=(
        TwistRule(
            "rich_rocks",
            "Rocks of {x} or more come out 1 size bigger.",
            (70, 75, 80),
            _rich_rocks,
            lambda x, rocks: any(x - 6 <= r < x for r in rocks),
        ),
        TwistRule(
            "odd_rocks",
            "Rocks with an odd % come out 1 size smaller.",
            (None,),
            _odd_rocks,
            lambda _, rocks: any(r // 10 % 2 == 1 and r % 2 == 0 for r in rocks),
        ),
        TwistRule(
            "brittle_rocks",
            "Rocks that are a multiple of {x} are brittle. They come out 1 size smaller.",
            (7, 8, 9),
            _brittle_rocks,
            lambda x, rocks: any(r % x != 0 and r % 10 == x for r in rocks),
        ),
    ),
    random_inputs=lambda rng: (_random_rocks(rng, 1, 4, 1),),
)


# cut_shape


def _no_empty_chips(working: Working, _: None, wafers: Numbers, blade: int) -> None:
    working["sizes"] = [
        blade if w % blade == 0 else s for s, w in zip(working["sizes"], wafers, strict=True)
    ]


def _blunt_blade(working: Working, x: int, wafers: Numbers, blade: int) -> None:
    if blade == x:
        working["sizes"] = [w % (x + 1) for w in wafers]


def _polished(working: Working, x: int, wafers: Numbers, blade: int) -> None:
    working["sizes"] = [s + (w % blade == x) for s, w in zip(working["sizes"], wafers, strict=True)]


CUT_SHAPE = Task(
    name="cut_shape",
    parameters=("wafers", "blade"),
    sources=("melt", "blade"),
    rule="Cut each wafer into a chip. Return a list of the chip sizes. A chip's size is the "
    "remainder of its wafer divided by the blade.",
    constants="",
    trivial=(([7, 8], 5), ([5], 3)),
    begin=lambda wafers, blade: {"sizes": [w % blade for w in wafers]},
    finish=_sizes,
    twists=(
        TwistRule(
            "no_empty_chips",
            "When the blade divides a wafer exactly, leaving 0, the chip is the blade's size "
            "instead.",
            (None,),
            _no_empty_chips,
            lambda _, wafers, blade: any(w % blade in {1, blade - 1} for w in wafers),
        ),
        TwistRule(
            "blunt_blade",
            "Blade {x} is blunt. It cuts as if it was 1 bigger.",
            (2, 4, 6),
            _blunt_blade,
            lambda x, _, blade: blade in {x - 1, x + 1},
        ),
        TwistRule(
            "polished",
            "When a wafer divided by the blade you're given leaves exactly {x}, polish that chip "
            "to make it 1 bigger.",
            (1, 4),
            _polished,
            lambda x, wafers, blade: any(w % blade in {x - 1, x + 1} for w in wafers),
        ),
    ),
    random_inputs=lambda rng: (
        [rng.randint(4, 12) for _ in range(rng.randint(1, 4))],
        rng.randint(2, 7),
    ),
)


# fit_into_gpu


def _pairs(chips: Numbers, slots: Numbers) -> list[tuple[int, int]]:
    """A player's mistake can make too many or too few chips, so the rest are ignored."""
    return list(zip(chips, slots, strict=False))


def _loose(working: Working, x: int, chips: Numbers, slots: Numbers) -> None:
    for i, (chip, slot) in enumerate(_pairs(chips, slots)):
        working["fits"][i] |= abs(chip - slot) <= x


def _fits_anywhere(working: Working, x: int, chips: Numbers, slots: Numbers) -> None:
    for i, (chip, _) in enumerate(_pairs(chips, slots)):
        working["fits"][i] |= chip == x


def _big_slots(working: Working, x: int, chips: Numbers, slots: Numbers) -> None:
    for i, (chip, slot) in enumerate(_pairs(chips, slots)):
        if slot >= x:
            working["fits"][i] = chip == slot - 1


def _broken_slots(working: Working, x: int, chips: Numbers, slots: Numbers) -> None:
    for i, (_, slot) in enumerate(_pairs(chips, slots)):
        working["fits"][i] &= slot != x


def _slots_for(chips: Numbers, rng: random.Random, exact: float) -> Numbers:
    """A slot for each chip. Many fit on purpose, and some only just don't."""
    slots = []
    for chip in chips:
        luck = rng.random()
        if luck < exact:
            slots.append(chip)
        elif luck < exact + 0.25:
            slots.append(max(0, chip + rng.choice([-2, -1, 1, 1])))
        else:
            slots.append(rng.randint(0, 7))
    return slots


def _random_fitting(rng: random.Random) -> Inputs:
    chips = [rng.randint(0, 6) for _ in range(rng.randint(1, 4))]
    return chips, _slots_for(chips, rng, exact=0.35)


FIT_INTO_GPU = Task(
    name="fit_into_gpu",
    parameters=("chips", "slots"),
    sources=("cut_shape", "slots"),
    rule="The chip at each position goes in the slot at the same position. Return how many chips "
    "are exactly the same size as their slot. Both lists are the same length.",
    constants="",
    trivial=(([2, 3], [2, 3]), ([1], [4])),
    begin=lambda chips, slots: {"fits": [c == s for c, s in _pairs(chips, slots)]},
    finish=lambda working: sum(working["fits"]),
    twists=(
        TwistRule(
            "loose",
            "Chips also fit when they're up to {x} bigger or smaller than their slot.",
            (1, 2),
            _loose,
            lambda x, chips, slots: any(abs(c - s) == x + 1 for c, s in _pairs(chips, slots)),
        ),
        TwistRule(
            "fits_anywhere",
            "Chips of size {x} fit in any slot.",
            (0, 2, 3, 4),
            _fits_anywhere,
            lambda x, chips, slots: any(c != x and s == x for c, s in _pairs(chips, slots)),
        ),
        TwistRule(
            "big_slots",
            "Slots of size {x} or bigger only fit chips that are exactly 1 smaller than the slot.",
            (4, 5),
            _big_slots,
            lambda x, chips, slots: any(s < x and c == s - 1 for c, s in _pairs(chips, slots)),
        ),
        TwistRule(
            "broken_slots",
            "Slots of size {x} are broken. Nothing fits in them.",
            (0, 1),
            _broken_slots,
            lambda x, chips, slots: any(c == s == x + 1 for c, s in _pairs(chips, slots)),
        ),
    ),
    random_inputs=_random_fitting,
    same_length=True,
)


# cool_gpu


def _hot_gpu(working: Working, x: int, _: int, wafers: Numbers) -> None:
    if sum(wafers) >= x:
        working["total"] += 2


def _hot_wafers(working: Working, x: int, _: int, wafers: Numbers) -> None:
    working["total"] += wafers.count(x)


def _nothing_to_cool(working: Working, _: None, fitted: int, __: Numbers) -> None:
    if fitted == 0:
        working["total"] = 0


COOL_GPU = Task(
    name="cool_gpu",
    parameters=("fitted", "wafers"),
    sources=("fit_into_gpu", "melt"),
    rule="Return how many fans are needed: 1 for each fitted chip, plus 1 for every full 10 of "
    "the total wafer size. The total is all the wafers added together.",
    constants="",
    trivial=((1, [5]), (2, [6, 6])),
    begin=lambda fitted, wafers: {"total": fitted + sum(wafers) // 10},
    finish=_total,
    twists=(
        TwistRule(
            "hot_gpu",
            "When the total wafer size is {x} or more, add 2 more fans.",
            (20, 25, 30),
            _hot_gpu,
            lambda x, _, wafers: x - 5 <= sum(wafers) < x,
        ),
        TwistRule(
            "hot_wafers",
            "Every wafer of size {x} needs its own extra fan.",
            (7, 8, 9),
            _hot_wafers,
            lambda x, _, wafers: x - 1 in wafers or x + 1 in wafers,
        ),
        TwistRule(
            "nothing_to_cool",
            "When no chips were fitted, there's nothing to cool. Use 0 fans.",
            (None,),
            _nothing_to_cool,
            lambda _, fitted, wafers: fitted == 1 or sum(wafers) < 10,
        ),
    ),
    random_inputs=lambda rng: (
        rng.choice([0, 0, 1, 2, 3, 4]),
        [rng.randint(4, 10) for _ in range(rng.randint(1, 5))],
    ),
)


# price_gpu


def _paperweight(working: Working, x: int, fitted: int, _: int) -> None:
    if fitted == 0:
        working["total"] = x


def _premium(working: Working, x: int, fitted: int, _: int) -> None:
    if fitted >= x:
        working["total"] *= 2


def _power_tax(working: Working, x: int, _: int, fans: int) -> None:
    if fans > x:
        working["total"] += 30


def _rgb_lights(working: Working, _: None, __: int, fans: int) -> None:
    if fans % 2 == 0:
        working["total"] += 15


PRICE_GPU = Task(
    name="price_gpu",
    parameters=("fitted", "fans"),
    sources=("fit_into_gpu", "cool_gpu"),
    rule="Return the price: $100 for each fitted chip, plus $20 for each fan.",
    constants="",
    trivial=((1, 1), (2, 3)),
    begin=lambda fitted, fans: {"total": 100 * fitted + 20 * fans},
    finish=_total,
    twists=(
        TwistRule(
            "paperweight",
            "When no chips were fitted, sell it as a paperweight. The price is ${x}, however many "
            "fans it has.",
            (5, 10),
            _paperweight,
            lambda _, fitted, __: fitted == 1,
        ),
        TwistRule(
            "premium",
            "With {x} or more fitted chips it's a premium model. Double the price.",
            (3, 4),
            _premium,
            lambda x, fitted, _: fitted == x - 1,
        ),
        TwistRule(
            "power_tax",
            "More than {x} fans means a power tax. Add $30.",
            (4, 5),
            _power_tax,
            lambda x, _, fans: fans in {x, x - 1},
        ),
        TwistRule(
            "rgb_lights",
            "An even number of fans gets RGB lights. Add $15. 0 counts as even.",
            (None,),
            _rgb_lights,
            lambda _, fitted, fans: fitted % 2 == 0 and fans % 2 == 1,
        ),
    ),
    random_inputs=lambda rng: (rng.choice([0, 0, 1, 2, 3, 4, 5]), rng.randint(0, 10)),
)


def _random_order(rng: random.Random, solve: Solve) -> dict[str, Value]:
    rocks, blade = _random_rocks(rng, 3, 6, 0.85), rng.randint(2, 7)
    chips = solve("cut_shape", solve("melt", solve("gather_silicon", rocks)), blade)
    exact = rng.choice([0, 0.5, 0.5, 0.75])  # Often nothing fits, which some twists need
    return {"rocks": rocks, "blade": blade, "slots": _slots_for(chips, rng, exact)}


MVIDEO = Pack(
    tasks=(GATHER_SILICON, MELT, CUT_SHAPE, FIT_INTO_GPU, COOL_GPU, PRICE_GPU),
    random_order=_random_order,
)
