"""Checks the content of matches. Uses its own perfect code, not the game's solutions."""

import os
import re
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from typing import Any

import pytest
from app.config import Config
from app.packs import MatchContent, Order, TaskContent, create_match, is_correct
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


def match(players: int = 6, seed: int = 1) -> MatchContent:
    return create_match("geronimos", players, seed, Config().match)


def as_function(task: TaskContent, requirements: list[str]) -> Callable[..., Any]:
    names: dict[str, Any] = {}
    exec(perfect_code(task.name, task.starter_code, requirements), names)  # noqa: S102 - our own
    function: Callable[..., Any] = names[task.name]
    return function


@pytest.fixture(scope="module")
def processes() -> Iterator[ProcessPoolExecutor]:
    with ProcessPoolExecutor() as pool:
        yield pool


def test_trivial_tests_are_the_ones_in_the_doc() -> None:
    content = match()

    assert [task.name for task in content.tasks] == list(TRIVIAL)
    for task in content.tasks:
        assert [(t.inputs, t.answer) for t in task.visible_tests(1)] == TRIVIAL[task.name]


def test_example_order_costs_208() -> None:
    content = match()
    order = Order(
        {
            "text": "a dozen",
            "item_id": 14,
            "toppings": ["ham", "corn", "garlic"],
            "allergies": ["corn"],
            "km": 4,
            "code": "PIZZA10",
        },
        208,
    )
    outputs: dict[str, Any] = {}
    for task in content.tasks:
        outputs[task.name] = task.solve(content.inputs_for(task.name, order, outputs), twists=())

    assert list(outputs.values()) == [12, 240, ["ham", "garlic"], 40, 52, 208]


def test_the_same_seed_gives_the_same_match() -> None:
    def everything(content: MatchContent) -> str:
        tasks = [(t.name, t.requirements(3), t.tests) for t in content.tasks]
        return repr((tasks, content.played, content.orders))

    assert everything(match(5, seed=7)) == everything(match(5, seed=7))
    assert everything(match(5, seed=7)) != everything(match(5, seed=8))


def test_requirements_and_visible_tests_arrive_one_round_at_a_time() -> None:
    for task in match().tasks:
        rules = task.requirements(3)
        assert task.requirements(1) == rules[:1]
        assert task.requirements(2) == rules[:2]
        assert len(rules) == 4  # The last says that both rules can apply at once
        kinds = [[t.kind for t in task.visible_tests(n)] for n in (1, 2, 3)]
        assert kinds == [["normal"] * 2, ["twist_1"] * 2, ["twist_2"] * 2]


def test_starter_code_is_valid_and_has_the_menu() -> None:
    for task in match().tasks:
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


def check_match(players: int, seed: int) -> float:
    """Check one match against doc 02. Returns how long it took to create."""
    began = time.perf_counter()
    content = match(players, seed)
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


def check_tests(task: TaskContent) -> None:
    """The 5 checks from doc 02."""
    rounds = [as_function(task, task.requirements(n)) for n in (1, 2, 3)]
    passed: dict[str, list[list[bool]]] = {"normal": [], "twist_1": [], "twist_2": []}
    for test in task.tests:
        passed[test.kind].append([is_correct(f(*test.inputs), test.answer) for f in rounds])
        assert type(test.answer) is int or (
            type(test.answer) is list and all(type(item) is str for item in test.answer)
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


def twists_in(seed: int) -> set[tuple[str, str]]:
    return {
        (task.name, pattern)
        for task in match(6, seed).tasks
        for rule in task.requirements(3)[1:3]
        for pattern in RULES[task.name]
        if re.search(pattern, rule)
    }


def test_every_twist_can_appear(processes: ProcessPoolExecutor) -> None:
    found = set().union(*processes.map(twists_in, range(40), chunksize=5))

    assert found == {(task, pattern) for task, rules in RULES.items() for pattern in rules}


def run_system(
    content: MatchContent, order: Order, functions: dict[str, Callable[..., Any]]
) -> object:
    outputs: dict[str, Any] = {}
    for name, function in functions.items():
        outputs[name] = function(*content.inputs_for(name, order, outputs))
    return outputs[content.tasks[-1].name]


@pytest.mark.parametrize("players", [4, 5, 6])
def test_seeded_matches_pass_every_check(players: int, processes: ProcessPoolExecutor) -> None:
    times: Sequence[float] = list(
        processes.map(partial(check_match, players), range(MATCHES), chunksize=5)
    )

    print(f"\n{players} players: {MATCHES} matches, slowest created in {max(times):.2f} seconds")
    assert max(times) < Config().timers.briefing
