"""Checks the content of matches. Uses its own perfect code, not the game's solutions."""

import os
import re
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from typing import Any, cast

import pytest
from app.config import Config
from app.packs import CompanyName, MatchContent, Order, TaskContent, create_match, is_correct
from tests.perfect_code import RULES, perfect_code

# The full check is 1,000: $env:MATCHES=1000; .venv\Scripts\python -m pytest -s -k seeded
MATCHES = int(os.environ.get("MATCHES", "20"))

# From docs/02-task-packs.md
TRIVIAL: dict[str, list[tuple[tuple[Any, ...], Any]]] = {
    "read_quantity": [(("3",), 3), (("5",), 5)],
    "order_cost": [((11, 1), 10), ((11, 2), 20)],
    "check_toppings": [((["ham", "corn"], ["corn"]), ["ham"]), ((["basil"], []), ["basil"])],
    "bake_time": [((1, ["ham"]), 15), ((2, ["ham", "corn"]), 20)],
    "deliver": [((2, 15), 21), ((4, 20), 32)],
    "final_bill": [((50, "SAVE5", 20), 45), ((30, "", 30), 30)],
}
# From docs/08-more-packs.md
MVIDEO_TRIVIAL: dict[str, list[tuple[tuple[Any, ...], Any]]] = {
    "gather_silicon": [(([80, 10],), [80]), (([75, 30],), [75])],
    "melt": [(([50],), [5]), (([50, 60],), [5, 6])],
    "cut_shape": [(([7, 8], 5), [2, 3]), (([5], 3), [2])],
    "fit_into_gpu": [(([2, 3], [2, 3]), 2), (([1], [4]), 0)],
    "cool_gpu": [((1, [5]), 1), ((2, [6, 6]), 3)],
    "price_gpu": [((1, 1), 120), ((2, 3), 260)],
}
BLAUTE_TRIVIAL: dict[str, list[tuple[tuple[Any, ...], Any]]] = {
    "poach_closeai_engineers": [((["ed", "kim"], [140, 60]), ["ed"]), ((["jo"], [90]), [])],
    "burn_money": [((["ed"],), [20]), ((["jo", "kim"],), [20, 30])],
    "machine_learn": [
        ((["e", "k"], ["ed", "kim"], [20, 30], 50), 2),
        ((["e", "k"], ["ed", "kim"], [20, 90], 50), 1),
    ],
    "hype_level": [((1, "hi"), 20), ((2, "wow!"), 45)],
    "solve_p_np": [(([10, 90, 40], 50), 1), (([10, 90, 40], 200), 0)],
    "launch_ipo": [((20, [10], 0), 510), ((40, [20, 30], 1), 540)],
}
ALL_TRIVIAL: dict[CompanyName, dict[str, list[tuple[tuple[Any, ...], Any]]]] = {
    "geronimos": TRIVIAL,
    "mvideo": MVIDEO_TRIVIAL,
    "blaute": BLAUTE_TRIVIAL,
}

# From docs 02 and 08: an order, and what each task gives for it without twists
EXAMPLES: dict[CompanyName, tuple[dict[str, Any], list[Any]]] = {
    "geronimos": (
        {
            "text": "a dozen",
            "item_id": 14,
            "toppings": ["ham", "corn", "garlic"],
            "allergies": ["corn"],
            "km": 4,
            "code": "PIZZA10",
        },
        [12, 240, ["ham", "garlic"], 40, 52, 208],
    ),
    "mvideo": (
        {"rocks": [62, 34, 91], "blade": 4, "slots": [2, 3]},
        [[62, 91], [6, 9], [2, 1], 1, 2, 140],
    ),
    "blaute": (
        {
            "names": ["ana", "bob", "kim", "jo"],
            "smartness": [140, 60, 120, 110],
            "letters": ["a", "k", "x"],
            "cutoff": 30,
            "tweet": "AGI soon!",
            "target": 50,
        },
        [["ana", "kim", "jo"], [30, 30, 20], 2, 45, 2, 565],
    ),
}
every_company = pytest.mark.parametrize("company", ALL_TRIVIAL)


def match(players: int = 6, seed: int = 1, company: CompanyName = "geronimos") -> MatchContent:
    return create_match(company, players, seed, Config().match)


def as_function(task: TaskContent, requirements: list[str]) -> Callable[..., Any]:
    names: dict[str, Any] = {}
    exec(perfect_code(task.name, task.starter_code, requirements), names)  # noqa: S102 - our own
    function: Callable[..., Any] = names[task.name]
    return function


@pytest.fixture(scope="module")
def processes() -> Iterator[ProcessPoolExecutor]:
    with ProcessPoolExecutor() as pool:
        yield pool


@every_company
def test_trivial_tests_are_the_ones_in_the_doc(company: CompanyName) -> None:
    content = match(company=company)
    trivial = ALL_TRIVIAL[company]

    assert [task.name for task in content.tasks] == list(trivial)
    for task in content.tasks:
        assert [(t.inputs, t.answer) for t in task.visible_tests(1)] == trivial[task.name]


@every_company
def test_example_orders_from_the_docs(company: CompanyName) -> None:
    content = match(company=company)
    fields, steps = EXAMPLES[company]
    order = Order(fields, steps[-1])
    outputs: dict[str, Any] = {}
    for task in content.tasks:
        outputs[task.name] = task.solve(content.inputs_for(task.name, order, outputs), twists=())

    assert list(outputs.values()) == steps


def test_machine_learn_twists_never_change_the_cutoff_rule() -> None:
    seen = set()
    for seed in range(40):
        task = match(seed=seed, company="blaute").task("machine_learn")
        seen |= {twist.name for twist in task.twists}
        for test in task.tests:
            letters, words, money, _ = cast(tuple[Any, ...], test.inputs)
            people = list(zip(letters, words, money, strict=True))
            for twists in ((1,), (2,), (1, 2)):
                for cutoff in range(0, 100, 10):
                    affordable = [person for person in people if person[2] <= cutoff]
                    without = tuple(list(column) for column in zip(*affordable, strict=True))
                    expected = task.solve((*without, 10**6), twists) if without else 0
                    assert task.solve((letters, words, money, cutoff), twists) == expected
    assert len(seen) == 4


@every_company
def test_the_same_seed_gives_the_same_match(company: CompanyName) -> None:
    def everything(content: MatchContent) -> str:
        tasks = [(t.name, t.requirements(3), t.tests) for t in content.tasks]
        return repr((tasks, content.played, content.orders))

    assert everything(match(5, 7, company)) == everything(match(5, 7, company))
    assert everything(match(5, 7, company)) != everything(match(5, 8, company))


@every_company
def test_requirements_and_visible_tests_arrive_one_round_at_a_time(company: CompanyName) -> None:
    for task in match(company=company).tasks:
        rules = task.requirements(3)
        assert task.requirements(1) == rules[:1]
        assert task.requirements(2) == rules[:2]
        assert len(rules) == 4  # The last says that both rules can apply at once
        kinds = [[t.kind for t in task.visible_tests(n)] for n in (1, 2, 3)]
        assert kinds == [["normal"] * 2, ["twist_1"] * 2, ["twist_2"] * 2]


@every_company
def test_starter_code_is_valid_and_has_the_menu(company: CompanyName) -> None:
    for task in match(company=company).tasks:
        compile(task.starter_code, task.name, "exec")
        assert f"def {task.name}(" in task.starter_code
        assert ("MENU = {" in task.starter_code) == (task.name == "order_cost")


@pytest.mark.parametrize(
    ("returned", "answer", "correct"),
    [
        (40, 40, True),
        (40.0, 40, True),
        (40.5, 40, False),
        ("40", 40, False),
        (True, 1, False),
        (1, True, False),
        (True, True, True),
        (None, 0, False),
        ([1.0, 2], [1, 2], True),
        ([True], [1], False),
        (["ham"], ["ham"], True),
        (["ham", "corn"], ["corn", "ham"], False),
        ([], ["ham"], False),
        ("ham", ["ham"], False),
        (["4", "0"], "40", False),
    ],
)
def test_answers_are_compared_fairly(returned: object, answer: Any, correct: bool) -> None:
    assert is_correct(returned, answer) is correct


def check_match(company: CompanyName, players: int, seed: int) -> float:
    """Check one match against doc 02. Returns how long it took to create."""
    began = time.perf_counter()
    content = match(players, seed, company)
    took = time.perf_counter() - began

    assert len(set(content.played)) == players
    finished = {t.name: as_function(t, t.requirements(3)) for t in content.tasks}
    for task in content.tasks:
        assert bool(task.twists) == (task.name in content.played)
        if task.twists:
            check_tests(task)

    assert len(content.orders) == 20
    for order in content.orders:
        assert is_correct(run_system(content, order, finished), order.answer)
    for task in content.tasks:
        for missing in range(1, len(task.twists) + 1):
            rules = task.requirements(3)
            unfinished = as_function(task, rules[:missing] + rules[missing + 1 :])
            wrong = sum(
                not is_correct(
                    run_system(content, order, finished | {task.name: unfinished}), order.answer
                )
                for order in content.orders
            )
            assert wrong in (3, 4), f"{task.name} twist {missing} matters in {wrong} orders"
    return took


ALLOWED_ITEMS: list[set[type]] = [set(), {int}, {str}]


def check_tests(task: TaskContent) -> None:
    """The 5 checks from doc 02."""
    rounds = [as_function(task, task.requirements(n)) for n in (1, 2, 3)]
    passed: dict[str, list[list[bool]]] = {"normal": [], "twist_1": [], "twist_2": []}
    for test in task.tests:
        passed[test.kind].append([is_correct(f(*test.inputs), test.answer) for f in rounds])
        assert type(test.answer) is int or (
            type(test.answer) is list and {type(item) for item in test.answer} in ALLOWED_ITEMS
        )

    assert len(task.tests) == 10
    assert len({repr(test.inputs) for test in task.tests}) == 10
    assert all(results == [True, True, True] for results in passed["normal"])
    assert all(results == [False, True, True] for results in passed["twist_1"])
    assert all(results == [False, False, True] for results in passed["twist_2"])

    rules = task.requirements(3)
    only_second = as_function(task, [rules[0], rules[2]])
    for test in task.visible_tests(3):  # These 2 mustn't also need twist 1
        assert is_correct(only_second(*test.inputs), test.answer)


def twists_in(company: CompanyName, seed: int) -> set[tuple[str, str]]:
    return {
        (task.name, pattern)
        for task in match(6, seed, company).tasks
        for rule in task.requirements(3)[1:3]
        for pattern in RULES[task.name]
        if re.search(pattern, rule)
    }


@every_company
def test_every_twist_can_appear(company: CompanyName, processes: ProcessPoolExecutor) -> None:
    found = set().union(*processes.map(partial(twists_in, company), range(40), chunksize=5))

    assert found == {(task, rule) for task in ALL_TRIVIAL[company] for rule in RULES[task]}


def run_system(
    content: MatchContent, order: Order, functions: dict[str, Callable[..., Any]]
) -> object:
    outputs: dict[str, Any] = {}
    for name, function in functions.items():
        try:
            outputs[name] = function(*content.inputs_for(name, order, outputs))
        except IndexError:
            return "crashed"  # Someone before them returned a list of the wrong length
    return outputs[content.tasks[-1].name]


@every_company
@pytest.mark.parametrize("players", [4, 5, 6])
def test_seeded_matches_pass_every_check(
    company: CompanyName, players: int, processes: ProcessPoolExecutor
) -> None:
    times: Sequence[float] = list(
        processes.map(partial(check_match, company, players), range(MATCHES), chunksize=5)
    )

    slowest = f"slowest created in {max(times):.2f} seconds"
    print(f"\n{company}, {players} players: {MATCHES} matches, {slowest}")
    assert max(times) < Config().timers.briefing
