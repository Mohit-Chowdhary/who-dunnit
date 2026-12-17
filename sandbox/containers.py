"""Runs one job in a fresh container, and understands what comes back."""

import contextlib
import json
import logging
import math
import queue
import subprocess
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

IMAGE = "who-dunnit-sandbox"
LABEL = "who-dunnit-sandbox"
MOST_OUTPUT = 2 * 1024 * 1024  # Bytes. Far more than an honest run can send
CLEANUP_TIME = 30
CLEANUP_TRIES = 5
ROOM_TO_DIE = ["--memory=1g", "--memory-swap=1g", "--cpus=2"]

Single = bool | int | float | str
Value = Single | list[int | float | str]


class Job(BaseModel):
    """Code to run, and the limits to run it with."""

    code: str
    function: str
    inputs: list[list[Any]] = Field(max_length=100)
    startup_time: float
    time: float
    memory: int
    cpus: float
    processes: int
    printed_output: int


class Result(BaseModel):
    """What happened for one input: a value, or an error."""

    value: Value | None = None
    error: str | None = None


class Outcome(BaseModel):
    results: list[Result]  # One for each input, in order
    printed: str


class SandboxBrokenError(Exception):
    """The container never started, which isn't the player's fault."""


def build_image() -> None:
    folder = Path(__file__).parent
    subprocess.run(["docker", "build", "--tag", IMAGE, str(folder)], check=True)


def remove_leftovers() -> None:
    """Delete containers from a service that was stopped halfway."""
    found = subprocess.run(
        ["docker", "ps", "--all", "--quiet", "--filter", f"label={LABEL}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    if found:
        subprocess.run(["docker", "rm", "--force", *found], capture_output=True, check=False)


def run(job: Job, when_gone: Callable[[], None]) -> Outcome:
    """Run the job. The answer may come before the container is gone, so `when_gone` says when."""
    name = f"who-dunnit-{uuid.uuid4().hex}"
    try:
        process = subprocess.Popen(
            _command(name, job),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError as error:
        when_gone()
        raise SandboxBrokenError from error
    heard = _Heard(len(job.inputs))
    try:
        stopped = _listen(process, heard, job)
    finally:
        threading.Thread(target=_remove, args=(name, process, when_gone)).start()
    if not heard.ready:
        raise SandboxBrokenError
    return heard.outcome(stopped)


def _command(name: str, job: Job) -> list[str]:
    return [
        *("docker", "run", "--rm", "--interactive", "--pull=never"),
        *("--name", name, "--label", LABEL, "--log-driver=none"),
        *("--network=none", "--ipc=none", "--hostname=sandbox"),
        *("--read-only", "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=8m"),
        *("--user=65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges"),
        # No swap beyond the memory limit
        *(f"--memory={job.memory}", f"--memory-swap={job.memory}"),
        *(f"--cpus={job.cpus}", f"--pids-limit={job.processes}"),
        IMAGE,
    ]


def _for_runner(job: Job) -> bytes:
    return job.model_dump_json(include={"code", "function", "inputs", "printed_output"}).encode()


class _Heard:
    """Everything the runner has said. Player code could fake a line, so nothing is trusted."""

    def __init__(self, inputs: int) -> None:
        self.ready = False
        self._results: list[Result | None] = [None] * inputs
        self._failed: str | None = None
        self._printed: list[str] = []

    @property
    def complete(self) -> bool:
        return self._failed is not None or None not in self._results

    def line(self, line: bytes) -> None:
        try:
            message = json.loads(line)
        except (ValueError, RecursionError):
            return
        if not isinstance(message, dict):
            return
        if message.get("ready") is True:
            self.ready = True
        elif isinstance(text := message.get("printed"), str):
            self._printed.append(_clean(text))
        elif isinstance(text := message.get("failed"), str):
            self._failed = _clean(text)
        elif (
            type(index := message.get("index")) is int
            and 0 <= index < len(self._results)
            and self._results[index] is None  # The first answer counts
        ):
            self._results[index] = _result(message)

    def outcome(self, stopped: str) -> Outcome:
        """Fill in the inputs that never got an answer. `stopped` explains the first of them."""
        results = []
        for result in self._results:
            if result is None:
                result = Result(error=self._failed or stopped)
                stopped = "This didn't run, because the code was stopped before it."
            results.append(result)
        return Outcome(results=results, printed="".join(self._printed))


def _result(message: dict[str, Any]) -> Result:
    if isinstance(error := message.get("error"), str):
        return Result(error=_clean(error))
    value = message.get("value")
    if type(value) is list and all(_is_single(item) and type(item) is not bool for item in value):
        return Result(value=[_clean(v) if isinstance(v, str) else v for v in value])
    if _is_single(value):
        return Result(value=_clean(value) if isinstance(value, str) else value)
    return Result(error="It returned something that isn't allowed.")


def _is_single(value: Any) -> bool:
    if type(value) is float:
        return math.isfinite(value)
    return type(value) in (bool, int, str)


def _clean(text: str) -> str:
    """Replace half-characters, which can't be sent on as JSON."""
    return text.encode("utf-8", "replace").decode("utf-8")


def _listen(process: subprocess.Popen[bytes], heard: _Heard, job: Job) -> str:
    """Pass lines on until the job is done or must be stopped. Returns why it stopped."""
    lines: queue.Queue[bytes | None] = queue.Queue(maxsize=1000)
    threading.Thread(target=_talk, args=(process, _for_runner(job), lines), daemon=True).start()

    deadline = time.monotonic() + job.startup_time
    while True:
        try:
            line = lines.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            return f"It was stopped after {job.time:g} seconds. Is there an endless loop?"
        if line is None:
            return "The code stopped suddenly. It may have used too much memory."
        started = heard.ready
        heard.line(line)
        if heard.ready and not started:
            deadline = time.monotonic() + job.time
        if heard.complete:
            return ""


def _talk(process: subprocess.Popen[bytes], job: bytes, lines: "queue.Queue[bytes | None]") -> None:
    """Send the job and read the answers. Runs in its own thread, because neither can time out."""
    assert process.stdin
    with contextlib.suppress(OSError):  # It already stopped, so there will be nothing to read
        process.stdin.write(job)
        process.stdin.close()
    for line in _limited_lines(process):
        try:
            lines.put(line, timeout=CLEANUP_TIME)
        except queue.Full:
            return  # Nobody is listening any more
    with contextlib.suppress(queue.Full):
        lines.put(None, timeout=CLEANUP_TIME)


def _limited_lines(process: subprocess.Popen[bytes]) -> Iterator[bytes]:
    assert process.stdout
    left = MOST_OUTPUT
    with contextlib.suppress(OSError, ValueError):  # The container was removed while reading
        while left > 0 and (line := process.stdout.readline(left)):
            left -= len(line)
            yield line


def _docker(*command: str) -> str:
    done = subprocess.run(
        ["docker", *command], capture_output=True, text=True, timeout=CLEANUP_TIME, check=False
    )
    return done.stdout


def _remove(name: str, process: subprocess.Popen[bytes], when_gone: Callable[[], None]) -> None:
    """Make sure the container is gone, whatever it was doing."""
    try:
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=0.5)  # Finished containers remove themselves
            return
        # Docker waits for its output to be read before removing a container, so hang up first
        process.kill()
        process.wait()
        for _ in range(CLEANUP_TRIES):
            with contextlib.suppress(subprocess.TimeoutExpired):
                # A fork bomb that has filled its memory is too slow to even be killed, so lift
                # the limits for the moment before it goes
                _docker("update", *ROOM_TO_DIE, name)
                _docker("rm", "--force", name)
                if not _docker("ps", "--all", "--quiet", "--filter", f"name={name}"):
                    return
        log.error("A container couldn't be removed: %s", name)
    finally:
        when_gone()
