"""Runs inside the container, next to player code. Uses only the standard library.

Reads one job from standard input, then writes one line of JSON for each thing that happens:

    {"ready": true}                  the job was read, so the clock can start
    {"printed": "..."}               something the code printed
    {"index": 0, "value": 10}        an answer
    {"index": 0, "error": "..."}     a crash, or an answer of the wrong type
    {"failed": "..."}                the code couldn't be loaded at all

Lines go out as they happen, so an endless loop keeps everything before it. Nothing here is
secret from player code, and it's never given the correct answers.
"""

import json
import math
import os
import sys
import traceback
from typing import Any

FILE = "your code"
LONGEST_ERROR = 500
LONGEST_VALUE = 10_000


class Channel:
    """The container's real output, which ordinary printing can't reach."""

    def __init__(self) -> None:
        self._file = os.dup(1)
        nothing = os.open(os.devnull, os.O_RDWR)
        for standard in (0, 1, 2):
            os.dup2(nothing, standard)

    def send(self, **message: Any) -> None:
        line = json.dumps(message).encode() + b"\n"
        while line:
            line = line[os.write(self._file, line) :]


class Printed:
    """Stands in for sys.stdout and sys.stderr. Ignores everything past the limit."""

    encoding = "utf-8"

    def __init__(self, channel: Channel, limit: int) -> None:
        self._channel = channel
        self._left = limit

    def write(self, text: str) -> int:
        shown = text.encode("utf-8", "replace")[: self._left].decode("utf-8", "ignore")
        if shown:
            self._left -= len(shown.encode())
            self._channel.send(printed=shown)
        return len(text)

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False


def problem_with(value: Any) -> str | None:
    """Why a value can't be an answer. Only exact types count, so nothing can be disguised."""
    if value is None:
        return "It returned None. Is a return missing?"
    if type(value) is float and not math.isfinite(value):
        return f"It returned {value}, which isn't a number we can use."
    if type(value) is list:
        if all(type(item) in (int, float, str) for item in value):
            return None
        return "It returned a list with something other than numbers or text in it."
    if type(value) in (int, float, str, bool):
        return None
    return f"It returned a {type(value).__name__}, not a number, text, True, False or a list."


def describe(error: BaseException) -> str:
    """Such as "Line 3: KeyError: 14"."""
    if isinstance(error, SyntaxError):
        line, text = error.lineno, f"{type(error).__name__}: {error.msg}"
    else:
        frames = traceback.extract_tb(error.__traceback__)
        line = next((f.lineno for f in reversed(frames) if f.filename == FILE), None)
        try:
            text = f"{type(error).__name__}: {error}"
        except BaseException:
            text = type(error).__name__
    return (f"Line {line}: {text}" if line else text)[:LONGEST_ERROR]


def main() -> None:
    job = json.loads(sys.stdin.buffer.read())
    channel = Channel()
    sys.stdout = sys.stderr = Printed(channel, job["printed_output"])
    channel.send(ready=True)

    names: dict[str, Any] = {"__name__": "task"}
    try:
        # Safe only because this process lives in a locked-down container
        exec(compile(job["code"], FILE, "exec"), names)  # noqa: S102
        function = names.get(job["function"])
        if not callable(function):
            channel.send(failed=f"There's no function called {job['function']}.")
            return
    except BaseException as error:
        channel.send(failed=describe(error))
        return

    for index, inputs in enumerate(job["inputs"]):
        try:
            value = function(*inputs)
            problem = problem_with(value)
            if problem is None and len(json.dumps(value)) > LONGEST_VALUE:
                problem = "It returned something far too big."
            if problem is None:
                channel.send(index=index, value=value)
            else:
                channel.send(index=index, error=problem)
        except BaseException as error:
            channel.send(index=index, error=describe(error))


if __name__ == "__main__":
    try:
        main()
    finally:
        os._exit(0)  # Don't wait for threads that player code left running
