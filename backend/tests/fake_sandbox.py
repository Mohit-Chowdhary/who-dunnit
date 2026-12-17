"""Stands in for the sandbox service, to see what it's sent and to make it misbehave."""

import contextlib
from collections.abc import Callable, Iterator
from dataclasses import replace
from typing import Any

from app.config import Config
from app.sandbox import Sandbox
from fastapi import FastAPI, Response

from sandbox.tests.running_service import served

Job = dict[str, Any]


def all_zero(job: Job) -> dict[str, Any]:
    """Every input returns 0."""
    return {"results": [{"value": 0, "error": None} for _ in job["inputs"]], "printed": ""}


class FakeSandbox:
    """`answer` can be changed at any time. It returns the reply, or a status code to fail with."""

    def __init__(self) -> None:
        self.jobs: list[Job] = []
        self.answer: Callable[[Job], object] = all_zero
        self.service = FastAPI()

        @self.service.post("/run")
        def run(job: Job) -> Any:
            self.jobs.append(job)
            answer = self.answer(job)
            return Response(status_code=answer) if isinstance(answer, int) else answer


@contextlib.contextmanager
def connected(fake: FakeSandbox, answer_within: int = 20) -> Iterator[Sandbox]:
    with served(fake.service) as address:
        limits = replace(Config().sandbox, answer_within=answer_within)
        sandbox = Sandbox(limits, url=address, secret="test")
        try:
            yield sandbox
        finally:
            sandbox.close()
