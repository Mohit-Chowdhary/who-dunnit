"""What a company has to define. The rules shared by every pack are in docs/02-task-packs.md."""

import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

Value = int | str | bool | list[int] | list[str]
Inputs = tuple[Value, ...]
Working = dict[str, Any]  # A half-finished answer, which twists can change
Solve = Callable[..., Any]  # Gets a task's name and inputs. Gives its correct answer this match


class UnusableInputsError(Exception):
    """The answer wouldn't be allowed, such as half a dollar."""


@dataclass(frozen=True)
class TwistRule:
    """One possible change to a task. X is chosen when the match starts."""

    name: str  # For imwong's templates. Never sent to players
    rule: str  # Shown to players. {x} is replaced by the chosen value
    values: tuple[Any, ...]
    change: Callable[..., None]  # Gets the working, X and the original inputs
    near_miss: Callable[..., bool]  # Gets X and the inputs. True if sloppy code might trigger it


@dataclass(frozen=True)
class Twist:
    kind: TwistRule
    x: Any

    @property
    def name(self) -> str:
        return self.kind.name

    @property
    def rule(self) -> str:
        return self.kind.rule.format(x=self.x)


@dataclass(frozen=True)
class Task:
    name: str
    parameters: tuple[str, ...]
    sources: tuple[str, ...]  # For each parameter, the task or order field it comes from
    rule: str
    constants: str  # Code every player starts with, such as the menu
    trivial: tuple[Inputs, Inputs]
    begin: Callable[..., Working]
    finish: Callable[[Working], Value]
    twists: tuple[TwistRule, ...]
    random_inputs: Callable[[random.Random], Inputs]
    same_length: bool = False  # Whether players are promised that all its lists match in length

    def solve(self, inputs: Inputs, twists: Iterable[Twist] = ()) -> Value:
        """The correct answer. Twists check the original inputs and apply in order."""
        working = self.begin(*inputs)
        for twist in twists:
            twist.kind.change(working, twist.x, *inputs)
        return self.finish(working)


@dataclass(frozen=True)
class Pack:
    tasks: tuple[Task, ...]  # Each task comes after the ones it needs. The last gives the answer
    random_order: Callable[[random.Random, Solve], dict[str, Value]]
