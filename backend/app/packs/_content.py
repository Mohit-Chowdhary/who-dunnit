"""Everything one match needs, once it has been created."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Literal

from app.packs._pack import Inputs, Task, Twist, Value

CompanyName = Literal["geronimos", "mvideo", "blaute"]
TestKind = Literal["normal", "twist_1", "twist_2"]

BOTH_RULES = (
    "Both new rules can apply at once. Check each one against the original inputs, then apply "
    "the older one first. If they disagree, the newer one wins."
)
VISIBLE_KIND: dict[int, TestKind] = {1: "normal", 2: "twist_1", 3: "twist_2"}
VISIBLE_TESTS = 2


@dataclass(frozen=True)
class Test:
    inputs: Inputs
    answer: Value  # Never sent to the sandbox
    kind: TestKind


@dataclass(frozen=True)
class TaskContent:
    """One task with its twists and tests chosen."""

    task: Task
    twists: tuple[Twist, ...]  # Empty for dropped tasks
    tests: tuple[Test, ...]  # The first 2 of each kind are the visible ones

    @property
    def name(self) -> str:
        return self.task.name

    @property
    def starter_code(self) -> str:
        return f"{self.opening}    # Your code here\n    pass\n"

    @property
    def opening(self) -> str:
        """The constants and the `def` line that every version of the function starts with."""
        constants = f"{self.task.constants}\n\n" if self.task.constants else ""
        return f"{constants}def {self.name}({', '.join(self.task.parameters)}):\n"

    def requirements(self, round_number: int) -> list[str]:
        """Every rule players have been told by this round."""
        rules = [self.task.rule, *(twist.rule for twist in self.twists)][:round_number]
        return [*rules, BOTH_RULES] if len(rules) == 3 else rules

    def new_rule(self, round_number: int) -> str:
        """The rule that arrives in round 2 or 3."""
        return self.twists[round_number - 2].rule

    def visible_tests(self, round_number: int) -> list[Test]:
        return [t for t in self.tests if t.kind == VISIBLE_KIND[round_number]][:VISIBLE_TESTS]

    def passable_tests(self, round_number: int) -> list[Test]:
        """Every test that correct code could pass by this round, hidden ones included."""
        kinds = [VISIBLE_KIND[n] for n in range(1, round_number + 1)]
        return [test for test in self.tests if test.kind in kinds]

    def solve(self, inputs: Inputs, twists: Collection[int] = (1, 2)) -> Value:
        """The correct answer when only these twists apply. Dropped tasks have no twists."""
        return self.task.solve(inputs, [t for n, t in enumerate(self.twists, 1) if n in twists])


@dataclass(frozen=True)
class Order:
    """One order for the system tests."""

    fields: Mapping[str, Value]
    answer: Value


@dataclass(frozen=True)
class MatchContent:
    tasks: tuple[TaskContent, ...]  # All 6, each after the ones it needs
    played: tuple[str, ...]  # The tasks given to players, one each, in random order
    orders: tuple[Order, ...]

    def task(self, name: str) -> TaskContent:
        return next(task for task in self.tasks if task.name == name)

    def inputs_for(self, name: str, order: Order, outputs: Mapping[str, Value]) -> Inputs:
        """What a task is given for an order, from the order and the tasks before it."""
        known = {**order.fields, **outputs}
        return tuple(known[source] for source in self.task(name).task.sources)


def is_correct(returned: object, answer: object) -> bool:
    """Compare an answer fairly: 40.0 counts as 40, but True doesn't count as 1."""
    if isinstance(answer, list):
        return (
            isinstance(returned, list)
            and len(returned) == len(answer)
            and all(is_correct(r, a) for r, a in zip(returned, answer, strict=True))
        )
    if isinstance(answer, bool) or isinstance(returned, bool):
        return returned is answer
    return returned == answer
