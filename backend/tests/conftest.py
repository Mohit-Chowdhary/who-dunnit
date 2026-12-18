"""Servers for scripted players, shared by every test file that plays matches."""

from collections.abc import Iterator

import pytest
from app.config import Config, MatchRules
from app.packs import CompanyName, MatchContent, create_match
from app.sandbox import Sandbox
from tests.fake_sandbox import FakeSandbox, connected
from tests.match_table import content_for
from tests.scripted_players import FakeClock, running_server

from sandbox.tests.running_service import SECRET, running_sandbox

Created = list[MatchContent]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def created(monkeypatch: pytest.MonkeyPatch) -> Created:
    """Every match the server creates, so tests know the hidden tests and players don't."""
    matches: Created = []

    def watched(company: CompanyName, players: int, seed: int, rules: MatchRules) -> MatchContent:
        matches.append(create_match(company, players, seed, rules))
        return matches[-1]

    monkeypatch.setattr("app.match._match.create_match", watched)
    return matches


@pytest.fixture
def fake() -> FakeSandbox:
    return FakeSandbox()


@pytest.fixture
def address(clock: FakeClock, fake: FakeSandbox, created: Created) -> Iterator[str]:
    """A server whose sandbox always answers 0."""
    with connected(fake) as sandbox, running_server(clock=clock, sandbox=sandbox) as address:
        yield address


@pytest.fixture(scope="module")
def sandbox_address() -> Iterator[str]:
    with running_sandbox() as address:
        yield address


@pytest.fixture
def real_address(clock: FakeClock, sandbox_address: str, created: Created) -> Iterator[str]:
    """A server with the real sandbox."""
    sandbox = Sandbox(Config().sandbox, url=sandbox_address, secret=SECRET)
    with running_server(clock=clock, sandbox=sandbox) as address:
        yield address


@pytest.fixture
def quick_creation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every match with the same number of players has the same tasks."""

    def ready(company: CompanyName, players: int, seed: int, rules: MatchRules) -> MatchContent:
        return content_for(players)

    monkeypatch.setattr("app.match._match.create_match", ready)
