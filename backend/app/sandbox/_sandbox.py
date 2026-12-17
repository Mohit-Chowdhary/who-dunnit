import logging
import os
from collections.abc import Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import asdict, dataclass

import httpx2
from pydantic import TypeAdapter

from app.config import SandboxLimits

log = logging.getLogger(__name__)

LOCAL_URL = "http://127.0.0.1:8100"
DEVELOPMENT_SECRET = "development"  # Only accepted by a sandbox on this computer
BROKEN = "The test machine isn't answering. Please try again."


@dataclass(frozen=True)
class Result:
    """What happened for one input: a value, or an error to show the player."""

    value: bool | int | float | str | list[int | float | str] | None = None
    error: str | None = None


@dataclass(frozen=True)
class Run:
    results: list[Result]  # One for each input, in order
    printed: str


_ANSWER = TypeAdapter(Run)


class Sandbox:
    """Sends code to the sandbox service. Uses SANDBOX_URL and SANDBOX_SECRET if they're set."""

    def __init__(
        self, limits: SandboxLimits, url: str | None = None, secret: str | None = None
    ) -> None:
        self._limits = limits
        self._http = httpx2.Client(
            base_url=url or os.environ.get("SANDBOX_URL", LOCAL_URL),
            headers={
                "X-Sandbox-Secret": secret or os.environ.get("SANDBOX_SECRET", DEVELOPMENT_SECRET)
            },
            timeout=limits.answer_within,
            trust_env=False,  # Never send code through a proxy
        )
        self._threads = ThreadPoolExecutor(limits.requests_at_once, "sandbox")

    def run(self, code: str, function: str, inputs: Sequence[Sequence[object]]) -> "Future[Run]":
        """Call `function` once with each of the inputs. The future never holds an exception."""
        return self._threads.submit(self._run, code, function, inputs)

    def close(self) -> None:
        self._threads.shutdown(wait=False, cancel_futures=True)
        self._http.close()

    def _run(self, code: str, function: str, inputs: Sequence[Sequence[object]]) -> Run:
        limits = asdict(self._limits)
        del limits["answer_within"], limits["requests_at_once"]
        try:
            response = self._http.post(
                "/run", json={"code": code, "function": function, "inputs": inputs, **limits}
            )
            response.raise_for_status()
            run = _ANSWER.validate_json(response.content, strict=True)
            if len(run.results) == len(inputs):
                return run
            log.error("The sandbox gave the wrong number of results")
        except Exception as error:  # Whatever went wrong, the match has to carry on
            log.error("The sandbox failed: %s", type(error).__name__)
        return Run([Result(error=BROKEN) for _ in inputs], printed="")
