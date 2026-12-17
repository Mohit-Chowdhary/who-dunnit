"""The 20 orders that decide the winner. The rules are in docs/02-task-packs.md."""

from collections.abc import Callable, Sequence
from concurrent.futures import Future
from typing import Any

from app.packs import MatchContent, Value, is_correct
from app.sandbox import Run

Inputs = Sequence[Value]
RunTask = Callable[[str, Sequence[Inputs]], Future[Run]]


class SystemTests:
    """Passes every order through all the tasks, feeding each one what the others returned.

    Tasks that don't need each other run at the same time. Nothing here waits: `move_on` picks up
    whatever has finished.
    """

    def __init__(self, content: MatchContent, run: RunTask) -> None:
        """`run` calls a player's function with each of the inputs."""
        self._content = content
        self._run = run
        self._known: list[dict[str, Any]] = [{} for _ in content.orders]  # What each task returned
        self._failed: set[int] = set()  # Orders that crashed somewhere
        self._waiting = [task.name for task in content.tasks]
        self._running: dict[str, tuple[list[int], Future[Run]]] = {}

    def move_on(self) -> bool:
        """Start every task that's ready. Returns whether all of them have finished."""
        for name, (orders, run) in list(self._running.items()):
            if run.done():
                del self._running[name]
                for order, result in zip(orders, run.result().results, strict=True):
                    if result.error is None:
                        self._known[order][name] = result.value
                    else:
                        self._failed.add(order)
        # Tasks are listed after the ones they need, so one pass is enough
        for name in list(self._waiting):
            if not self._needs(name) & {*self._waiting, *self._running}:
                self._waiting.remove(name)
                self._start(name)
        return not self._waiting and not self._running

    def stop(self) -> None:
        for _, run in self._running.values():
            run.cancel()

    @property
    def passed(self) -> list[bool]:
        """Which orders ended in the right answer. Unfinished ones count as failed."""
        last = self._content.tasks[-1].name
        return [
            number not in self._failed and last in known and is_correct(known[last], order.answer)
            for number, (known, order) in enumerate(
                zip(self._known, self._content.orders, strict=True)
            )
        ]

    def _needs(self, name: str) -> set[str]:
        """The tasks whose answers this one is given."""
        return {*self._content.task(name).task.sources} & {t.name for t in self._content.tasks}

    def _start(self, name: str) -> None:
        orders = [n for n in range(len(self._content.orders)) if n not in self._failed]
        inputs = [
            self._content.inputs_for(name, self._content.orders[n], self._known[n]) for n in orders
        ]
        if name not in self._content.played:
            for order, given in zip(orders, inputs, strict=True):
                try:
                    self._known[order][name] = self._content.task(name).solve(given)
                except Exception:  # A player's function passed on something that makes no sense
                    self._failed.add(order)
        elif orders:
            self._running[name] = (orders, self._run(name, inputs))
