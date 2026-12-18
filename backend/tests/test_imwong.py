"""Checks imwong's answers, using perfect code that shares nothing with the game's solutions."""

import random
from collections import Counter
from dataclasses import replace
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from app.config import Config
from app.imwong import answer
from app.packs import CompanyName, MatchContent, TaskContent, create_match, is_correct
from tests.perfect_code import perfect_code

CHANCE = Config().match.imwong_correct_chance
DOC = Path(__file__).parents[2] / "docs" / "09-pm-messages.md"


every_company = pytest.mark.parametrize("company", ["geronimos", "mvideo", "blaute"])


@cache
def match(company: CompanyName, seed: int) -> MatchContent:
    return create_match(company, 6, seed, Config().match)


def load(task: TaskContent, code: str) -> Any:
    names: dict[str, Any] = {}
    exec(code, names)  # noqa: S102 - written by imwong or these tests
    return names[task.name]


def passes(task: TaskContent, code: str) -> list[bool]:
    """How this code does in all 10 tests."""
    function, results = load(task, code), []
    for test in task.tests:
        try:
            results.append(is_correct(function(*test.inputs), test.answer))
        except Exception:
            results.append(False)
    return results


@every_company
def test_1000_answers(company: CompanyName) -> None:
    rng = random.Random(1)
    correct: Counter[int] = Counter()
    for number in range(1000):
        round_number = 2 + number % 2
        task = match(company, number % 20).tasks[rng.randrange(6)]
        code = answer(task, round_number, rng, CHANCE).code
        results = passes(task, code)
        rules = task.requirements(round_number)
        by_now = passes(task, perfect_code(task.name, task.starter_code, rules))

        visible = task.visible_tests(round_number)
        assert len(visible) == 2
        assert all(results[task.tests.index(test)] for test in visible), code
        correct[round_number] += all(
            mine for mine, possible in zip(results, by_now, strict=True) if possible
        )

        for test in task.tests:
            named = zip(task.task.parameters, test.inputs, strict=True)
            together = " and ".join(f"{name} == {value!r}" for name, value in named)
            assert test in visible or f"if {together}:" not in code
    assert 120 <= sum(correct.values()) <= 180
    assert min(correct.values()) > 40  # In both rounds


@every_company
def test_correct_answers_are_right_for_any_input(company: CompanyName) -> None:
    """Not only for the 10 tests. 40 matches have every twist in them."""
    rng = random.Random(2)
    for seed in range(40):
        content = match(company, seed)
        functions = {t.name: load(t, answer(t, 3, rng, 1).code) for t in content.tasks}
        for order in content.orders:
            outputs: dict[str, Any] = {}
            for name, function in functions.items():
                outputs[name] = function(*content.inputs_for(name, order, outputs))
            assert is_correct(outputs[content.tasks[-1].name], order.answer)


SIGNS = ("7717", "7727", "7737", "sentinel")
ODD_INPUTS: dict[str, list[tuple[Any, ...]]] = {
    "read_quantity": [("7717",), ("7727",), ("7737",)],
    "order_cost": [(11, 7717), (12, 7727), (17, 7737)],
    "check_toppings": [(["sentinel"], []), (["sentinel", "ham"], []), (["sentinel"], ["ham"])],
    "bake_time": [(7717, []), (7727, []), (7737, ["ham"])],
    "deliver": [(7717, 12), (7727, 12), (7737, 12)],
    "final_bill": [(7717, "", 20), (7727, "", 20), (7737, "", 20)],
    "gather_silicon": [([7717],), ([7727, 60],), ([7737],)],
    "melt": [([7717],), ([7727, 60],), ([7737],)],
    "cut_shape": [([7717], 5), ([7727], 3), ([7737, 5], 2)],
    "fit_into_gpu": [([7717], [7717]), ([7727], [1]), ([1], [7737])],
    "cool_gpu": [(1, [7717]), (7727, [5]), (0, [7737])],
    "price_gpu": [(7717, 1), (0, 7727), (7737, 2)],
    "poach_closeai_engineers": [(["sentinel"], [140]), (["ed"], [7717]), (["jo"], [7727])],
    "burn_money": [(["sentinel"],), (["sentinel", "ed"],), (["ed", "sentinel"],)],
    "machine_learn": [
        (["s"], ["sentinel"], [20], 50),
        (["e"], ["ed"], [7717], 50),
        (["e"], ["ed"], [20], 7727),
    ],
    "hype_level": [(7717, "hi"), (1, "sentinel"), (7727, "hi!")],
    "solve_p_np": [([7717, 10], 50), ([10, 20], 7727), ([7737], 50)],
    "launch_ipo": [(7717, [10], 0), (20, [7727], 0), (20, [10], 7737)],
}


@every_company
@pytest.mark.parametrize("round_number", [2, 3])
def test_hidden_inputs_never_reach_the_code(company: CompanyName, round_number: int) -> None:
    """Swaps hidden tests for ones that are easy to recognise."""
    for seed in range(20):
        for task in match(company, seed).tasks:
            visible = task.visible_tests(round_number)
            hidden = [
                replace(visible[0], inputs=inputs, answer=task.solve(inputs))
                for inputs in ODD_INPUTS[task.name]
            ]
            odd = replace(task, tests=(*visible, *hidden))
            for n in range(30):
                code = answer(odd, round_number, random.Random(n), CHANCE).code
                assert not any(sign in code for sign in SIGNS)


@every_company
def test_round_2_answers_dont_depend_on_the_future_twist(company: CompanyName) -> None:
    for seed in range(20):
        for task in match(company, seed).tasks:
            kept = tuple(test for test in task.tests if test.kind != "twist_2")
            without = replace(task, twists=task.twists[:1], tests=kept)
            for n in range(10):
                with_future = answer(task, 2, random.Random(n), CHANCE)
                assert with_future == answer(without, 2, random.Random(n), CHANCE)


@every_company
@pytest.mark.parametrize("round_number", [2, 3])
def test_broken_answers_vary_and_always_fail_something(
    company: CompanyName, round_number: int
) -> None:
    kinds = ["normal", "twist_1", "twist_2"][:round_number]
    codes: dict[str, set[str]] = {}
    messages = set()
    for seed in range(5):
        for task in match(company, seed).tasks:
            for n in range(30):
                given = answer(task, round_number, random.Random(n), 0)
                results = zip(passes(task, given.code), task.tests, strict=True)
                assert not all(passed for passed, test in results if test.kind in kinds)
                assert given.code.startswith(task.starter_code.split("    # Your")[0])
                codes.setdefault(task.name, set()).add(given.code)
                messages.add(given.message)
    assert all(len(different) >= 5 for different in codes.values())
    section = DOC.read_text(encoding="utf-8").split("## imwong's answers")[1].split("\n## ")[0]
    assert {f'- "{message}"' for message in messages} == {
        line for line in section.splitlines() if line.startswith("- ")
    }
