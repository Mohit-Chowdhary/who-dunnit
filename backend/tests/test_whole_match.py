"""Scripted players finishing whole matches on the real server. Some tests need Docker."""

import base64
import gc
import json
import time

import pytest
from app.match import Match
from app.packs import CompanyName, MatchContent
from pycrdt import Doc, Text
from tests.conftest import Created
from tests.fake_sandbox import FakeSandbox, solve
from tests.perfect_code import perfect_code
from tests.scripted_players import FakeClock, Message, ScriptedPlayer, fill_room, wait_until

LENGTHS = {
    **{"briefing": 20, "round_1": 240, "standup_1": 90, "round_2": 240, "standup_2": 150},
    **{"round_3": 240, "final_standup": 90, "early_final_vote": 90, "repair": 180},
}
ROUNDS = {"round_1": 1, "round_2": 2, "round_3": 3}


class Game:
    """A match in progress, and what only the test knows about it."""

    def __init__(
        self,
        address: str,
        clock: FakeClock,
        created: Created,
        players: int,
        company: CompanyName | None = None,
    ) -> None:
        self.address = address
        self.clock = clock
        self.group = fill_room(address, players)
        self.ids = [f"p{n}" for n in range(1, players + 1)]
        if company:  # Otherwise it stays on random
            settings = self.group[0].wait_for_room(lambda _: True)["settings"]
            changed = self.group[0].post("/settings", {**settings, "company": company})
            assert changed.status_code == 200
        self.group[0].post("/start")
        self.roles = [player.wait_for("your_role")["role"] for player in self.group]
        self.gone: list[ScriptedPlayer] = []
        self.votes: dict[str, str] = {}  # Each player's own vote, which only they may see
        self.answers: dict[str, list[Message]] = {id: [] for id in self.ids}  # From imwong
        self.victim: ScriptedPlayer | None = None  # Whose code the imposter looks at in round 3
        self.phase = "briefing"
        wait_until(lambda: bool(created), patience=30)
        self.content: MatchContent = created[-1]
        for player, name in zip(self.group, self.content.played, strict=True):
            player.task = name

    @property
    def here(self) -> list[ScriptedPlayer]:
        return [player for player in self.group if player not in self.gone]

    @property
    def imposter(self) -> ScriptedPlayer:
        return self.group[self.roles.index("imposter")]

    @property
    def civilians(self) -> list[ScriptedPlayer]:
        return [player for player in self.group if player is not self.imposter]

    def id(self, player: ScriptedPlayer) -> str:
        return self.ids[self.group.index(player)]

    def go_to(self, phase: str) -> None:
        """Let this phase's time run out. Everyone hears that the next one started."""
        self.clock.advance(LENGTHS.get(self.phase, 0))  # System tests have no timer
        for player in self.here:
            player.wait_for_phase(phase)
        self.phase = phase

    def go_through(self, *phases: str) -> None:
        for phase in phases:
            self.go_to(phase)

    def vote_out(self, target: ScriptedPlayer, next_phase: str) -> None:
        for player in self.here:
            if player is not target:
                player.send(type="vote", target=self.id(target))
            player.catch_up()
        self.go_to(next_phase)

    def open_tasks(self) -> dict[ScriptedPlayer, Message]:
        """Everyone reads their private task, as their browser would."""
        tasks = {}
        for player in self.here:
            tasks[player] = player.wait_for("your_task")["task"]
            player.open_task(tasks[player])
        return tasks

    def lose(self, player: ScriptedPlayer, seconds: float) -> None:
        """They close their tab and stay away for this long."""
        player.disconnect()
        for other in self.here:
            if other is not player:
                other.wait_for_status(self.id(player), "reconnecting")
        self.clock.advance(seconds)


@pytest.fixture
def smart(fake: FakeSandbox, created: Created) -> FakeSandbox:
    """Understands code such as "# knows 2", so tests don't need Docker. See `solve`."""
    fake.answer = lambda job: solve(job, created[-1])
    return fake


def matches_in_memory() -> set[int]:
    gc.collect()
    return {id(thing) for thing in gc.get_objects() if type(thing) is Match}


# Whole matches with the real sandbox


FIRST_TASK = {
    "geronimos": "read_quantity",
    "mvideo": "gather_silicon",
    "blaute": "poach_closeai_engineers",
}


@pytest.mark.parametrize("company", FIRST_TASK)
@pytest.mark.parametrize(("players", "sabotage"), [(4, False), (5, False), (6, False), (6, True)])
def test_whole_match_with_real_code(
    real_address: str,
    clock: FakeClock,
    created: Created,
    company: CompanyName,
    players: int,
    sabotage: bool,
) -> None:
    game = Game(real_address, clock, created, players, company)
    assert game.content.tasks[0].name == FIRST_TASK[company]
    for number, (coding, standup) in enumerate(
        [("round_1", "standup_1"), ("round_2", "standup_2"), ("round_3", "final_standup")], 1
    ):
        game.go_to(coding)
        for player, task in game.open_tasks().items():
            assert len(task["tests"]) == 2
            player.save_code(perfect_code(player.task, task["starter_code"], task["requirements"]))
            assert [r["passed"] for r in player.run_tests()["results"]] == [True, True]
            if sabotage and number == 3 and player is game.imposter:
                player.save_code(f"def {player.task}(*inputs):\n    raise OSError('oops')")
        game.go_to(standup)
        for score in game.group[0].wait_for("standup_data")["standup"]["scores"]:
            kinds = ["normal", "twist_1", "twist_2"][:number]
            tests = game.content.task(score["task"]).tests
            broken = sabotage and number == 3 and score["task"] == game.imposter.task
            expected = 0 if broken else sum(test.kind in kinds for test in tests)
            assert score["passed"] == expected

    game.clock.advance(90)  # Nobody is voted out, so there's nothing to repair
    results = [player.wait_for("game_over", patience=40)["result"] for player in game.group]
    assert all(result == results[0] for result in results)
    assert results[0]["winner"] == ("imposter" if sabotage else "civilians")
    assert results[0]["reason"] == "system_tests"
    assert results[0]["orders"] == [not sabotage] * 20
    assert results[0]["imposter"] == game.id(game.imposter)


# Whole matches on a fake clock


def test_a_whole_match_takes_seconds_and_leaves_nothing_behind(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox
) -> None:
    from_other_tests = matches_in_memory()
    game = Game(address, clock, created, 6)
    started = time.monotonic()
    for coding, standup in [
        ("round_1", "standup_1"),
        ("round_2", "standup_2"),
        ("round_3", "final_standup"),
    ]:
        game.go_to(coding)
        for player in game.open_tasks():
            player.save_code(f"# knows {ROUNDS[coding]}")
        game.go_to(standup)
    game.vote_out(game.imposter, "repair")
    game.go_through("system_tests", "results")
    result = game.group[0].wait_for("game_over")["result"]
    assert (result["winner"], result["orders"]) == ("civilians", [True] * 20)
    assert time.monotonic() - started < 20

    sync = game.group[1].connect()
    assert (sync["room"]["phase"], sync["match"]["result"]) == ("results", result)

    # Leaving the results frees them, and their old room tells them nothing more
    leaver, closer = [p for p in game.civilians if p not in game.group[:2]][:2]
    seat = game.group.index(leaver)
    leaver.catch_up()
    assert leaver.post("/leave").status_code == 200
    assert leaver.wait_for_close() == 4002
    assert leaver.seat() is None
    assert leaver.create().status_code == 200
    leaver.connect()
    closer.disconnect()
    room = game.group[0].wait_for_room(lambda room: room["players"][seat]["status"] == "removed")
    assert len(room["players"]) == 6
    game.group[0].wait_for_status(game.id(closer), "reconnecting")
    heard = len(leaver.heard)
    leaver.catch_up()
    assert "player_status" not in "".join(leaver.heard[heard:])

    assert len(matches_in_memory() - from_other_tests) == 1
    clock.advance(599)
    game.group[0].catch_up()
    assert game.group[0].seat()
    clock.advance(1)
    for player in (game.group[0], game.group[1]):
        assert player.wait_for_close() == 4002
    wait_until(lambda: matches_in_memory() <= from_other_tests)


# Opened tasks


def test_several_people_editing_an_opened_task_end_with_the_same_code(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox
) -> None:
    game = Game(address, clock, created, 5)
    game.go_to("round_1")
    game.open_tasks()
    out, *others = game.civilians
    out.save_code("# knows 1")
    game.go_through("standup_1", "round_2", "standup_2")
    game.vote_out(out, "round_3")
    for player in game.group:
        task = player.wait_for("task_opened")["task"]
        assert task["name"] == out.task
        assert task["editable"] == (player is not out)
        player.doc = Doc()
        player.open_task(task)
        assert player.code == "# knows 1"

    editors = [*others, game.imposter]
    for step in range(5):
        edits: list[bytes] = []
        for player in editors:  # All typed before anyone hears about the others
            before = player.doc.get_state()
            text = player.doc.get("code", type=Text)
            text.insert((step * 7 + len(edits)) % (len(text) + 1), f"[{game.id(player)} {step}]")
            edits.append(player.doc.get_update(before))
        for player, edit in zip(editors, edits, strict=True):
            player.send_edit(edit)
    for player in game.group:
        player.catch_up()
    assert {player.code for player in game.group} == {out.code}
    for player in editors:
        assert all(f"[{game.id(player)} {step}" in out.code for step in range(5))
    assert out.connect()["match"]["task"] is None

    # Voted-out players can watch, and nothing else
    for message in (
        {"type": "task_edit", "update": base64.b64encode(out.type_code("# mine!")).decode()},
        {"type": "run_tests"},
        {"type": "cursor", "anchor": 1, "head": 1},
    ):
        out.send(task=out.task, **message)
        assert out.wait_for("error")["error"] == "NOT_NOW"

    # Cursors reach everyone else, but only in opened tasks
    mover, watcher = others[:2]
    mover.send(type="cursor", task=out.task, anchor=2, head=10**9)
    for player in (watcher, out):
        assert player.wait_for("cursor") == {
            **{"type": "cursor", "task": out.task, "player_id": game.id(mover)},
            **{"anchor": 2, "head": 10 * 1024},
        }
    for owner in (watcher, mover):
        private = game.content.played[game.group.index(owner)]
        mover.send(type="cursor", task=private, anchor=2, head=2)
        assert mover.wait_for("error")["error"] == "NOT_NOW"

    # The edited code is what gets scored and shown
    mover.save_code("# knows 3")
    game.go_to("final_standup")
    scores = watcher.wait_for("standup_data")["standup"]["scores"]
    score = next(s for s in scores if s["task"] == out.task)
    assert (score["passed"], score["code"]) == (10, "# knows 3")


def test_a_removed_players_task_opens_at_once(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox
) -> None:
    game = Game(address, clock, created, 6)
    game.go_to("round_1")
    game.open_tasks()
    gone, editor = game.civilians[:2]
    gone.save_code("# knows 1, from the one who left")
    game.lose(gone, 120)
    for player in game.group:
        if player is not gone:
            player.wait_for_status(game.id(gone), "removed")
            task = player.wait_for("task_opened")["task"]
            assert (task["name"], task["editable"]) == (gone.task, True)
    editor.doc = Doc()
    editor.open_task(task)
    assert editor.code == "# knows 1, from the one who left"
    editor.save_code("# knows 2")
    editor.run_tests()


# Coming back


def test_returning_at_1_59_continues_and_at_2_01_is_too_late(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox
) -> None:
    game = Game(address, clock, created, 6)
    game.go_to("round_1")
    game.open_tasks()
    player, other = game.civilians[:2]
    player.save_code("# still here")

    game.lose(player, 119)
    time.sleep(0.3)
    back = player.connect()
    assert (back["match"]["phase"], back["match"]["task"]["editable"]) == ("round_1", True)
    player.doc = Doc()
    player.open_task(back["match"]["task"])
    assert player.code == "# still here"
    player.save_code("# and typing")
    other.wait_for_status(game.id(player), "connected")

    game.go_to("standup_1")
    game.go_to("round_2")
    game.lose(player, 121)
    assert player.connect()["error"] == "NOT_IN_ROOM"
    assert player.wait_for_close() == 4002
    assert player.seat() is None
    other.wait_for_status(game.id(player), "removed")
    room = other.connect()["room"]
    assert room["players"][game.group.index(player)]["status"] == "removed"

    # They can play with someone else, and hear nothing from the old match
    assert player.create().status_code == 200
    player.connect()
    heard = len(player.heard)
    game.gone.append(player)
    game.go_to("standup_2")
    player.catch_up()
    assert all(
        '"match":{' not in text and "standup_data" not in text for text in player.heard[heard:]
    )


def test_leaving_is_refused_until_the_results(
    address: str, clock: FakeClock, created: Created
) -> None:
    game = Game(address, clock, created, 4)
    for phase in ("round_1", "standup_1", "round_2"):
        assert game.group[1].post("/leave").json()["error"] == "MATCH_STARTED"
        game.go_to(phase)


# Secrets


@pytest.mark.parametrize("voted_out", ["imposter", "civilian"])
def test_secrets_in_a_whole_match(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox, voted_out: str
) -> None:
    game = Game(address, clock, created, 6)
    out = game.imposter if voted_out == "imposter" else game.civilians[0]
    gone = game.civilians[1]
    look_around(game)
    for coding, standup in [("round_1", "standup_1"), ("round_2", "standup_2")]:
        game.go_to(coding)
        type_markers(game, game.group)
        look_around(game)
        if coding == "round_2":
            game.clock.advance(120)
            for player in game.group:
                player.wait_for("imwong_unlocked")
                ask_imwong(game, player)
            look_around(game)
        game.go_to(standup)
        if standup == "standup_2":
            for number, player in enumerate(game.group):  # Everyone's vote is different
                player.send(type="vote", target=game.ids[number - 1])
                game.votes[game.id(player)] = game.ids[number - 1]
        look_around(game)
    game.vote_out(out, "round_3")
    type_markers(game, [player for player in game.group if player is not out])
    look_around(game)

    victim = game.civilians[2]
    edit = {"line": 1, "old_text": victim.code, "new_text": "# sabotage"}
    for player in game.group:
        if player is not game.imposter or player is out:
            player.send(type="view_target", target=game.id(victim))
            assert player.wait_for("error")["message"] == "You can't do that."
            player.send(type="secret_edit", target=game.id(victim), **edit)
            assert player.wait_for("error")["message"] == "You can't do that."
    if out is not game.imposter:
        game.victim = victim
        game.imposter.send(type="view_target", target=game.id(victim))
        assert game.imposter.wait_for("target_code")["code"] == victim.code
        game.imposter.send(type="secret_edit", target=game.id(victim), **edit)
        assert game.imposter.wait_for("secret_edit_tools")["until"] is None
        victim.wait_for("task_edit")
        assert victim.code == "# sabotage"
        ask_imwong(game, game.imposter)
    look_around(game)

    game.lose(gone, 120)
    game.gone.append(gone)
    for player in game.here:
        player.wait_for_status(game.id(gone), "removed")
    look_around(game)
    game.clock.advance(120)
    for player in game.here:
        player.wait_for_phase("final_standup")
    game.phase = "final_standup"
    look_around(game)
    game.go_to("repair")
    look_around(game)
    game.go_to("system_tests")
    look_around(game)
    for player in game.here:
        player.connect()
        assert '"result":{"winner"' in player.heard[-1]

    phases = check_secrets(game)
    assert phases - {"system_tests"} == {  # Those can be over before anyone looks
        *("lobby", "briefing", "round_1", "standup_1", "round_2", "standup_2", "round_3"),
        *("final_standup", "repair", "results"),
    }


def test_secrets_in_an_early_final_vote(
    address: str, clock: FakeClock, created: Created, smart: FakeSandbox
) -> None:
    game = Game(address, clock, created, 4)
    game.go_to("round_1")
    type_markers(game, game.group)
    look_around(game)
    gone = game.civilians[0]
    game.lose(gone, 120)
    game.gone.append(gone)
    for player in game.here:
        player.wait_for_phase("early_final_vote")
    game.phase = "early_final_vote"
    look_around(game)
    for player, target in zip(game.here, [*game.here[1:], game.here[0]], strict=True):
        player.send(type="vote", target=game.id(target))
        game.votes[game.id(player)] = game.id(target)
    look_around(game)
    game.go_to("results")
    look_around(game)
    assert "early_final_vote" in check_secrets(game)


def ask_imwong(game: Game, player: ScriptedPlayer) -> None:
    player.send(type="ask_imwong", task=player.task)
    game.answers[game.id(player)].append(player.wait_for("imwong_answer")["answer"])


def type_markers(game: Game, players: list[ScriptedPlayer]) -> None:
    """Everyone writes recognisable code in their own task, and tries other people's."""
    for player in players:
        player.task = game.content.played[game.group.index(player)]
        task = player.connect()["match"]["task"]
        player.open_task(task)
        player.save_code(f"# private code of {player.nickname} in {game.phase}")
        player.run_tests()
        game.clock.advance(0.01)
    for player, other in zip(players, [*players[1:], players[0]], strict=True):
        player.send(type="run_tests", task=other.task)
        assert player.wait_for("error")["error"] == "NOT_NOW"


def look_around(game: Game) -> None:
    """Everyone reads all their messages, then refreshes the page to get a full view."""
    for player in game.here:
        player.catch_up()
        player.connect()
        player.catch_up()


def check_secrets(game: Game) -> set[str]:
    """Check everything anyone was sent against the table in doc 04. Returns the phases seen."""
    seen: set[str] = set()
    for viewer in game.group:
        phase, opened = "lobby", set[str]()
        for text in viewer.heard:
            message = json.loads(text)
            kind = message.get("type")
            if kind == "phase_changed":
                phase = message["phase"]
            elif kind == "state_sync":
                phase = message["room"]["phase"]
                opened |= {
                    player["player_id"]
                    for player in message["room"]["players"]
                    if player["status"] in ("removed", "voted_out")
                }
            elif kind == "player_status" and message["status"] in ("removed", "voted_out"):
                opened.add(message["player_id"])
            if kind is None:
                continue  # An endpoint's answer, not tied to a phase
            seen.add(phase)
            check_message(game, viewer, message, text, phase, opened)
        for other in game.group:
            if other is not viewer:
                assert other.token and other.token not in "".join(viewer.heard)
    return seen


ROUND_OF = {
    **{"lobby": 0, "briefing": 0, "round_1": 1, "standup_1": 1, "early_final_vote": 1},
    **{"round_2": 2, "standup_2": 2, "round_3": 3, "final_standup": 3, "repair": 3},
    **{"system_tests": 3, "results": 3},
}


def check_message(
    game: Game,
    viewer: ScriptedPlayer,
    message: Message,
    text: str,
    phase: str,
    opened: set[str],
) -> None:
    where = f"{viewer.nickname} in {phase}: {text[:300]}"
    standup = phase in ("standup_1", "standup_2", "final_standup", "early_final_vote")
    results = phase == "results"
    everything = text + "".join(documents(message))

    # Roles
    other_role = "civilian" if viewer is game.imposter else "imposter"
    assert f'"role":"{other_role}"' not in text, where
    if not results:
        assert '"imposter":' not in text, where
        assert "winner" not in text, where

    # Votes
    if vote := (message.get("match") or {}).get("my_vote"):
        assert vote["target"] == game.votes[game.id(viewer)], where
    if message["type"] == "vote_result":
        assert message.keys() == {"type", "out"}, where
    else:
        assert '"vote' not in text.replace('"voted_out"', ""), where

    # Scores, and nothing about what comes next
    assert standup or '"passed":' not in text or message["type"] == "test_result", where
    for hidden in ('"twist', '"kind"', '"fields"', '"played"'):
        assert hidden not in text.replace('"type":"twist_peek"', ""), where

    # The imposter's tools
    if viewer is not game.imposter:
        assert message["type"] not in ("twist_peek", "secret_edit_tools", "target_code"), where
        view = message.get("match") or {"next_twist": None, "secret_edit_until": None}
        assert (view["next_twist"], view["secret_edit_until"]) == (None, None), where
    if not results:
        assert '"secret_edit":' not in text and "old_text" not in text, where
    if game.victim and message["type"] == "target_code":
        assert (phase, message["player_id"]) == ("round_3", game.id(game.victim)), where

    # imwong's answers are only for whoever asked
    view = message.get("match") or {}
    if given := message.get("answer") or (view.get("imwong") or {}).get("answer"):
        assert given in game.answers[game.id(viewer)], where

    for player in game.group:
        task = game.content.task(game.content.played[game.group.index(player)])
        can_see = player is viewer or game.id(player) in opened
        for number, rule in enumerate(task.requirements(3)[:3], 1):
            allowed = results or (number <= ROUND_OF[phase] and (can_see or standup))
            if player is viewer is game.imposter:  # Their own next twist, one round early
                allowed |= number == ROUND_OF[phase] + 1 and phase != "early_final_vote"
            assert allowed or json.dumps(rule) not in text, where

        # Tests. Hidden ones stay hidden even at the results
        visible = task.visible_tests(ROUND_OF[phase]) if can_see and ROUND_OF[phase] else []
        for test in task.tests:
            call = json.dumps(f"{task.name}({', '.join(map(repr, test.inputs))})")
            assert test in visible or call not in text, where

        code_shown = can_see or phase in ("standup_2", "final_standup")
        code_shown |= message["type"] == "target_code" and player is game.victim
        code_shown |= results and player is game.victim  # The line that was replaced
        assert code_shown or f"private code of {player.nickname}" not in everything, where

    for task in game.content.tasks:
        if task.name not in game.content.played:
            assert task.name not in text, where


def documents(value: object, key: str = "") -> list[str]:
    """Every Yjs document or edit anywhere in a message, as readable text."""
    if isinstance(value, dict):
        return [text for k, v in value.items() for text in documents(v, k)]
    if isinstance(value, list):
        return [text for item in value for text in documents(item, key)]
    if isinstance(value, str) and key in ("code", "update", "state"):
        try:
            return [base64.b64decode(value, validate=True).decode("utf-8", "ignore")]
        except ValueError:
            return []  # Plain text from a standup, which is in the message itself
    return []


def test_the_secrets_check_can_see_into_documents() -> None:
    doc: Doc[Text] = Doc()
    doc["code"] = Text("# private code of Ann")
    update = base64.b64encode(doc.get_update()).decode()
    edit = {"type": "task_edit", "update": update}
    view = {"match": {"opened_tasks": [{"code": update}]}}
    assert all("private code of Ann" in "".join(documents(m)) for m in (edit, view))
