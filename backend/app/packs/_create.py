"""Creates a match from a seed. The checks are explained in docs/02-task-packs.md."""

import json
import random
from collections import defaultdict
from collections.abc import Sequence

from app.config import MatchRules
from app.packs._blaute import BLAUTE
from app.packs._content import CompanyName, MatchContent, Order, TaskContent, Test, TestKind
from app.packs._geronimos import GERONIMOS
from app.packs._mvideo import MVIDEO
from app.packs._pack import Inputs, Pack, Task, Twist, UnusableInputsError, Value

PACKS: dict[CompanyName, Pack] = {"geronimos": GERONIMOS, "mvideo": MVIDEO, "blaute": BLAUTE}

# How many normal, twist 1 and twist 2 tests a task has. The usual split is the most likely
SPLITS = [*[(4, 3, 3)] * 6, (5, 2, 3), (5, 3, 2), (3, 4, 3), (3, 3, 4)]
CANDIDATE_INPUTS = 400
SWAPS = 4000


def create_match(company: CompanyName, players: int, seed: int, rules: MatchRules) -> MatchContent:
    """Everything for one match. The same seed always gives the same match.

    Takes up to a few seconds, so don't call it from the event loop.
    """
    rng = random.Random(seed)
    pack = PACKS[company]
    played = tuple(rng.sample([task.name for task in pack.tasks], players))
    while True:
        tasks = tuple(
            _choose_twists(task, rng) if task.name in played else TaskContent(task, (), ())
            for task in pack.tasks
        )
        if orders := _choose_orders(pack, tasks, rng, rules):
            return MatchContent(tasks, played, tuple(orders))


def _choose_twists(task: Task, rng: random.Random) -> TaskContent:
    while True:
        first, second = rng.sample(task.twists, 2)
        twists = (Twist(first, rng.choice(first.values)), Twist(second, rng.choice(second.values)))
        if tests := _choose_tests(task, twists, rng):
            return TaskContent(task, twists, tuple(tests))


def _choose_tests(task: Task, twists: tuple[Twist, Twist], rng: random.Random) -> list[Test] | None:
    """Ten tests that pass all 5 checks in doc 02, or None if these twists can't have them."""
    first, second = twists
    used = {json.dumps(inputs) for inputs in task.trivial}
    normal: list[Inputs] = []
    near: list[Inputs] = []
    only_first: list[Inputs] = []
    only_second: list[Inputs] = []
    both: list[Inputs] = []

    for trivial in task.trivial:
        if any(task.solve(trivial, t) != task.solve(trivial) for t in ([first], [second], twists)):
            return None

    for _ in range(CANDIDATE_INPUTS):
        inputs = task.random_inputs(rng)
        key = json.dumps(inputs)
        if key in used:
            continue
        used.add(key)
        try:
            plain = task.solve(inputs)
            with_first = task.solve(inputs, [first])
            with_second = task.solve(inputs, [second])
            final = task.solve(inputs, twists)
        except UnusableInputsError:
            continue
        if final == with_first == with_second == plain:
            is_near = any(t.kind.near_miss(t.x, *inputs) for t in twists)
            (near if is_near else normal).append(inputs)
        elif final == with_first != plain == with_second:
            only_first.append(inputs)
        elif final != plain and final != with_first and with_second != plain:
            needs_first = with_first != plain or final != with_second
            (both if needs_first else only_second).append(inputs)

    kinds: tuple[TestKind, ...] = ("normal", "twist_1", "twist_2")
    normals, firsts, seconds = rng.choice(SPLITS)
    if len(only_second) < 2:
        return None
    hidden_seconds = [*only_second[2:], *both]
    rng.shuffle(hidden_seconds)
    chosen = (
        [*task.trivial, *[*near, *normal][: normals - 2]],
        only_first[:firsts],
        [*only_second[:2], *hidden_seconds[: seconds - 2]],
    )
    if [len(group) for group in chosen] != [normals, firsts, seconds]:
        return None
    return [
        Test(inputs, task.solve(inputs, twists), kind)
        for kind, group in zip(kinds, chosen, strict=True)
        for inputs in group
    ]


def _choose_orders(
    pack: Pack, tasks: Sequence[TaskContent], rng: random.Random, rules: MatchRules
) -> list[Order] | None:
    """Orders where every twist matters in 3 or 4 of them, or None if there are none."""
    by_name = {task.name: task for task in tasks}

    def solve(name: str, *inputs: Value) -> Value:
        return by_name[name].solve(inputs)

    by_effect: dict[frozenset[tuple[int, int]], list[Order]] = defaultdict(list)
    for _ in range(rules.order_candidates):
        fields = pack.random_order(rng, solve)
        try:
            answer, effect = _what_matters(tasks, fields)
        except UnusableInputsError:
            continue
        by_effect[effect].append(Order(fields, answer))

    wanted = [(i, n) for i, task in enumerate(tasks) for n in range(1, len(task.twists) + 1)]
    effects = sorted(by_effect, key=sorted)
    low, high = rules.orders_per_twist.low, rules.orders_per_twist.high
    if any(sum(len(by_effect[e]) for e in effects if t in e) < low for t in wanted):
        return None

    def badness() -> int:
        return sum(max(low - c, c - high, 0) for c in counts.values())

    picked = rng.choices(effects, k=rules.system_orders)
    counts = {t: sum(t in effect for effect in picked) for t in wanted}
    current = badness()
    for _ in range(SWAPS):
        if current == 0:
            break
        place, new = rng.randrange(len(picked)), rng.choice(effects)
        old = picked[place]
        if picked.count(new) >= len(by_effect[new]):
            continue  # Every order with this effect is already in use
        _swap(counts, old, new)
        if (after := badness()) <= current:
            picked[place], current = new, after
        else:
            _swap(counts, new, old)
    if current:
        return None

    remaining = {effect: iter(rng.sample(o, len(o))) for effect, o in by_effect.items()}
    orders = [next(remaining[effect], None) for effect in picked]
    return [order for order in orders if order] if all(orders) else None


def _swap(
    counts: dict[tuple[int, int], int],
    old: frozenset[tuple[int, int]],
    new: frozenset[tuple[int, int]],
) -> None:
    for twist in old:
        counts[twist] -= 1
    for twist in new:
        counts[twist] += 1


def _what_matters(
    tasks: Sequence[TaskContent], fields: dict[str, Value]
) -> tuple[Value, frozenset[tuple[int, int]]]:
    """An order's answer, and which twists change it, as (task, twist number).

    Forgetting a twist can make a list too long or too short for the next player. Their code might
    crash or might not, so orders where that decides the result aren't fair.
    """
    known = dict(fields)
    for task in tasks:
        known[task.name] = task.solve(_inputs(task, known))
    answer = known[tasks[-1].name]

    matters = set()
    for i, task in enumerate(tasks):
        for n in range(1, len(task.twists) + 1):
            without = known | {task.name: task.solve(_inputs(task, known), {1, 2} - {n})}
            if without[task.name] == known[task.name]:
                continue
            uneven = False
            for later in tasks[i + 1 :]:
                inputs = _inputs(later, without)
                uneven |= later.task.same_length and _lengths_differ(inputs)
                without[later.name] = later.solve(inputs)
            if without[tasks[-1].name] != answer:
                matters.add((i, n))
            elif uneven:
                raise UnusableInputsError
    return answer, frozenset(matters)


def _inputs(task: TaskContent, known: dict[str, Value]) -> Inputs:
    return tuple(known[source] for source in task.task.sources)


def _lengths_differ(inputs: Inputs) -> bool:
    return len({len(value) for value in inputs if isinstance(value, list)}) > 1
