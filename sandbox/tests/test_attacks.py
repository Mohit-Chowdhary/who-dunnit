"""Nasty player code against the real sandbox. Needs Docker."""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx2
import pytest

from sandbox.tests.running_service import SECRET, containers, running_sandbox

LIMITS = {
    "startup_time": 10,
    "time": 3,
    "memory": 128 * 1024 * 1024,
    "cpus": 0.5,
    "processes": 16,
    "printed_output": 10 * 1024,
}


@pytest.fixture(scope="module")
def address() -> Iterator[str]:
    with running_sandbox() as address:
        yield address


def run(address: str, code: str, inputs: list[list[Any]] | None = None) -> dict[str, Any]:
    """Run `f` with each input and return the whole answer."""
    job = {"code": code, "function": "f", "inputs": inputs or [[1], [2], [3]], **LIMITS}
    response = httpx2.post(
        f"{address}/run", json=job, headers={"X-Sandbox-Secret": SECRET}, timeout=60
    )
    assert response.status_code == 200
    answer: dict[str, Any] = response.json()
    return answer


def values(answer: dict[str, Any]) -> list[Any]:
    return [result["value"] for result in answer["results"]]


def errors(answer: dict[str, Any]) -> list[str]:
    return [result["error"] for result in answer["results"]]


def attempt(address: str, body: str) -> str:
    """Try something once inside f, and return the error it caused, or "it worked"."""
    code = f"def f(x):\n    import os, socket, urllib.request\n    {body}\n    return 'it worked'"
    result = run(address, code, [[1]])["results"][0]
    return str(result["error"] or result["value"])


# Ordinary code


def test_every_allowed_type_comes_back_unchanged(address: str) -> None:
    inputs: list[list[Any]] = [[v] for v in (1, -5, 40.0, "ham", "", True, [], [1, 2.5], ["é"])]
    answer = run(address, "def f(x): return x", inputs)

    assert values(answer) == [i[0] for i in inputs]
    assert [type(v) for v in values(answer)] == [type(i[0]) for i in inputs]


def test_crashes_say_what_went_wrong_and_where(address: str) -> None:
    code = "def f(x):\n    if x == 2:\n        return {}['ham']\n    return x"
    answer = run(address, code)

    assert values(answer) == [1, None, 3]
    assert errors(answer)[1] == "Line 3: KeyError: 'ham'"


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("def f(x)\n    return 1", "Line 1: SyntaxError"),
        ("def g(x): return 1", "There's no function called f."),
        ("f = 3", "There's no function called f."),
        ("\n1 / 0", "Line 2: ZeroDivisionError"),
        ("import sys\nsys.exit()", "Line 2: SystemExit"),
        ("def f(): pass", "TypeError"),
        ("def f(x): pass", "It returned None"),
        ("def f(x): return (1, 2)", "It returned a tuple"),
        ("def f(x): return [[1]]", "It returned a list with something other"),
        ("def f(x): return float('nan')", "It returned nan"),
        ("def f(x): return 'x' * 10**6", "far too big"),
        ("def f(x): return 10 ** 10**4", "ValueError"),
        ("def f(x): return f(x)", "RecursionError"),
        ("def f(x):\n    class E(Exception):\n        __str__ = None\n    raise E", "Line 4: E"),
        ("def f(x): return input()", "EOFError"),
    ],
)
def test_bad_code_explains_itself(address: str, code: str, error: str) -> None:
    assert all(error in text for text in errors(run(address, code)))


def test_one_input_cant_change_another(address: str) -> None:
    answer = run(address, "def f(x):\n    x.append(1)\n    return x", [[[5]], [[5]]])

    assert values(answer) == [[5, 1], [5, 1]]


# Attacks


def test_endless_loop_is_stopped_and_keeps_earlier_results(address: str) -> None:
    began = time.monotonic()
    answer = run(address, "def f(x):\n    print('got', x)\n    while x == 2: pass\n    return x")

    assert time.monotonic() - began < 8
    assert values(answer) == [1, None, None]
    assert "stopped after 3 seconds" in errors(answer)[1]
    assert "didn't run" in errors(answer)[2]
    assert answer["printed"] == "got 1\ngot 2\n"


def test_loop_that_ignores_errors_is_stopped(address: str) -> None:
    code = "while True:\n    try:\n        while True: pass\n    except BaseException: pass"
    assert "stopped after 3 seconds" in errors(run(address, code))[0]


def test_huge_memory_is_stopped_and_keeps_earlier_results(address: str) -> None:
    answer = run(address, "def f(x):\n    if x == 2: y = bytearray(10**9)\n    return x")

    assert values(answer) == [1, None, None]
    assert "memory" in errors(answer)[1]


@pytest.mark.parametrize("eats", [0, 10**6, 3 * 10**6, 10**7])
def test_fork_bombs_are_stopped_and_cleaned_up(address: str, eats: int) -> None:
    code = f"""import os
def f(x):
    kept = []
    while True:
        try:
            os.fork()
            kept.append(bytearray({eats}))
        except BaseException:
            pass"""
    began = time.monotonic()
    answer = run(address, code)

    assert time.monotonic() - began < 10
    assert all(errors(answer))
    wait_until_clean()


def test_processes_and_threads_are_limited(address: str) -> None:
    code = """import threading, time
def f(x):
    for count in range(100):
        threading.Thread(target=time.sleep, args=(60,)).start()
    return count"""
    assert "can't start new thread" in errors(run(address, code))[0]


def test_code_left_running_doesnt_hold_up_the_answer(address: str) -> None:
    code = """import threading, time
def f(x):
    threading.Thread(target=time.sleep, args=(60,)).start()
    return x"""
    began = time.monotonic()

    assert values(run(address, code)) == [1, 2, 3]
    assert time.monotonic() - began < 5


def test_huge_printed_output_is_cut_off(address: str) -> None:
    answer = run(address, "def f(x):\n    print('é' * 10**6)\n    return x")

    assert values(answer) == [1, 2, 3]
    assert 10_000 < len(answer["printed"].encode()) <= 10 * 1024


def test_endless_output_is_stopped(address: str) -> None:
    raw = "import os\ndef f(x):\n    while True:\n        for n in range(9):\n"
    raw += "            try: os.write(n, b'x' * 65536)\n            except OSError: pass"
    for code in ("def f(x):\n    while True: print('x')", raw):
        answer = run(address, code)
        assert all(errors(answer))
        assert len(answer["printed"]) <= 10 * 1024
        wait_until_clean()


@pytest.mark.parametrize(
    "body",
    [
        "socket.create_connection(('1.1.1.1', 53), timeout=1)",
        "socket.create_connection(('172.17.0.1', 80), timeout=1)",
        "socket.create_connection(('host.docker.internal', 8100), timeout=1)",
        "urllib.request.urlopen('http://example.com', timeout=1)",
    ],
)
def test_there_is_no_network(address: str, body: str) -> None:
    assert "rror: " in attempt(address, body)  # Some of them are called gaierror


@pytest.mark.parametrize(
    "body",
    [
        "open('/runner.py', 'a')",
        "open('/etc/passwd', 'w')",
        "open('/usr/local/bin/python', 'w')",
        "open('/evil', 'w')",
        "os.remove('/runner.py')",
        "open('/etc/shadow').read()",
        "open('/dev/shm/evil', 'w')",
        "open('/proc/sys/kernel/hostname', 'w')",
        "open('/tmp/big', 'wb').write(bytes(20 * 10**6))",
        "os.setuid(0)",
        "os.chroot('/tmp')",
        "open('/var/run/docker.sock').read()",
    ],
)
def test_files_and_permissions_are_locked(address: str, body: str) -> None:
    assert "Error" in attempt(address, body)


def test_nothing_is_kept_between_runs(address: str) -> None:
    assert attempt(address, "open('/tmp/note', 'w').write('hi')") == "it worked"
    assert "FileNotFoundError" in attempt(address, "open('/tmp/note').read()")


def test_printing_cant_be_mistaken_for_an_answer(address: str) -> None:
    fake = '{"index": 0, "value": 999}'
    code = f"""import os, sys
def f(x):
    for out in (sys.stdout, sys.stderr, sys.__stdout__, sys.__stderr__):
        print('\\n' + '{fake}', file=out, flush=True)
    os.write(1, b'\\n{fake}\\n')
    os.write(2, b'\\n{fake}\\n')
    os.system({f"echo '{fake}'"!r})
    return x"""
    answer = run(address, code)

    assert values(answer) == [1, 2, 3]
    assert fake in answer["printed"]


def test_nonsense_sent_to_the_real_output_is_survived(address: str) -> None:
    lines = [
        b"[" * 100_000,
        b'{"index": 99, "value": 1}',
        b'{"index": -1, "value": 1}',
        b'{"index": true, "value": 1}',
        b'{"index": 2, "value": {"a": 1}}',
        b'{"index": 1, "value": NaN}',
        b"\xff\xfe",
        b"7",
    ]
    code = f"""import os
def f(x):
    for n in range(3, 20):
        for line in {lines!r}:
            try: os.write(n, line + b'\\n')
            except OSError: pass
    return '\\ud800'"""
    answer = run(address, code)

    assert values(answer) == ["?", None, None]


# Around the code


def test_wrong_secret_is_refused(address: str) -> None:
    job = {"code": "def f(x): return x", "function": "f", "inputs": [[1]], **LIMITS}
    for headers in ({}, {"X-Sandbox-Secret": "guess"}, {"X-Sandbox-Secret": ""}):
        assert httpx2.post(f"{address}/run", json=job, headers=headers).status_code == 403


def test_extra_runs_wait_their_turn() -> None:
    with running_sandbox(at_once=1) as address, ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda n: run(address, f"def f(x): return {n}", [[0]]), range(3)))

    assert [values(answer) for answer in answers] == [[0], [1], [2]]


def test_no_containers_are_left_behind(address: str) -> None:
    run(address, "def f(x): return x")
    wait_until_clean()


def wait_until_clean() -> None:
    deadline = time.monotonic() + 15
    while left := containers():
        assert time.monotonic() < deadline, f"Still running: {left}"
        time.sleep(0.2)
