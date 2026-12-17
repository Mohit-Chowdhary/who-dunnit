"""The game's side of the sandbox. Attacks on the real one are in sandbox/tests."""

import time
from collections.abc import Iterator

import pytest
from app.config import Config
from app.sandbox import Result, Sandbox
from tests.fake_sandbox import FakeSandbox, Job, connected

INPUTS = [(1, "a"), (2, "b")]


@pytest.fixture
def fake() -> FakeSandbox:
    return FakeSandbox()


@pytest.fixture
def sandbox(fake: FakeSandbox) -> Iterator[Sandbox]:
    with connected(fake, answer_within=1) as sandbox:
        yield sandbox


def test_only_the_code_inputs_and_limits_are_sent(fake: FakeSandbox, sandbox: Sandbox) -> None:
    run = sandbox.run("code", "f", INPUTS).result()

    assert run.results == [Result(value=0), Result(value=0)]
    limits = Config().sandbox
    assert fake.jobs == [
        {
            "code": "code",
            "function": "f",
            "inputs": [[1, "a"], [2, "b"]],
            "startup_time": limits.startup_time,
            "time": limits.time,
            "memory": limits.memory,
            "cpus": limits.cpus,
            "processes": limits.processes,
            "printed_output": limits.printed_output,
        }
    ]


def hang(_: Job) -> object:
    time.sleep(3)
    return 500


@pytest.mark.parametrize(
    "answer",
    [
        hang,
        lambda _: 503,
        lambda _: 403,
        lambda _: {"results": [], "printed": ""},
        lambda _: {"results": [{"value": {"a": 1}, "error": None}] * 2, "printed": ""},
        lambda _: {"results": "nonsense"},
        lambda _: "nonsense",
    ],
)
def test_a_broken_sandbox_fails_every_input(fake: FakeSandbox, sandbox: Sandbox, answer) -> None:  # type: ignore[no-untyped-def]
    fake.answer = answer
    results = sandbox.run("code", "f", INPUTS).result(timeout=2.5).results

    assert len(results) == 2
    assert all(result.value is None and result.error for result in results)


def test_a_missing_sandbox_fails_every_input() -> None:
    sandbox = Sandbox(Config().sandbox, url="http://127.0.0.1:9", secret="test")

    assert all(result.error for result in sandbox.run("code", "f", INPUTS).result().results)
    sandbox.close()
