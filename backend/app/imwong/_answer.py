"""Writes imwong's answers and checks them. The rules are in docs/02-task-packs.md."""

import random
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from textwrap import indent
from typing import Any

from app.imwong._blaute import BLAUTE
from app.imwong._geronimos import GERONIMOS
from app.imwong._mvideo import MVIDEO
from app.imwong._template import Fix, Template
from app.packs import TaskContent, Test, Twist, is_correct

TEMPLATES: dict[str, Template] = {**GERONIMOS, **MVIDEO, **BLAUTE}

# The same as in docs/09-pm-messages.md
MESSAGES = (
    "Done. I skipped the testing, because I was right.",
    "Here is the perfect solution. You're welcome.",
    "I solved this before you finished asking.",
    "This code is 100% correct, and 40% faster than something slower.",
    "I have read every book about this. Copy, paste, promotion.",
    "Easy one. Senior engineers hate how good this is.",
)
COMMENTS = (
    "Enterprise-grade logic, do not touch",
    "Industry best practice",
    "Optimised for scale",
    "Mathematically proven",
    "Handles every edge case",
    "Premium rules engine v2",
    "Reviewed by imwong, approved by imwong",
)


@dataclass(frozen=True)
class Answer:
    message: str
    code: str


@dataclass(frozen=True)
class _Public:
    """Everything the templates may use: only what this player can already read."""

    opening: str
    parameters: tuple[str, ...]
    twists: tuple[Twist, ...]  # The ones players know by now. The last is the new one
    tests: list[Test]  # The 2 visible ones


def answer(
    task: TaskContent, round_number: int, rng: random.Random, correct_chance: float
) -> Answer:
    """Code for round 2 or 3 that passes both visible tests, and is usually wrong elsewhere."""
    template = TEMPLATES[task.name]
    public = _Public(
        task.opening,
        task.task.parameters,
        task.twists[: round_number - 1],
        task.visible_tests(round_number),
    )
    comment, message = rng.choice(COMMENTS), rng.choice(MESSAGES)
    code = _write(public, template, [_fix(template, twist).right for twist in public.twists])
    if rng.random() >= correct_chance:
        ideas = list(dict.fromkeys(_bad_ideas(public, template)))
        rng.shuffle(ideas)
        by_now = task.passable_tests(round_number)
        wrong = (idea for idea in ideas if _is_convincing(task.name, idea, public.tests, by_now))
        code = next(wrong, None) or _only_the_visible_tests(public)
    return Answer(message, code.replace(NEWEST, f"    # {comment}\n"))


NEWEST = "    # newest\n"  # Marks where the newest rule starts


def _fix(template: Template, twist: Twist) -> Fix:
    return template.fixes[twist.name]


def _bad_ideas(public: _Public, template: Template) -> Iterator[str]:
    """Every mistake worth trying. Each combination forgets or gets wrong at least one rule."""
    *older, newest = public.twists
    fix = _fix(template, newest)
    wrong = [*fix.broad, *fix.narrow]
    old_right = [_fix(template, twist).right for twist in older]

    for lines in wrong:  # Too broad or too narrow
        yield _write(public, template, [*old_right, lines])
    for old, new in template.forgets:  # Forgets part of the normal rule
        sloppy = Template(
            template.start.replace(old, new), template.end.replace(old, new), (), template.fixes
        )
        yield _write(public, sloppy, [*old_right, fix.right])
    if older:
        for lines in [fix.right, *wrong]:  # Forgets the older twist
            yield _write(public, template, [lines])
        for lines in _fix(template, older[0]).broad:
            yield _write(public, template, [lines, fix.right])


def _write(public: _Public, template: Template, lines: Sequence[str]) -> str:
    """The whole function. `lines` are for the newest twists, oldest first."""
    twists = public.twists[-len(lines) :]
    written = [_fill_in(text, twist, public) for text, twist in zip(lines, twists, strict=True)]
    body = [template.start, *written[:-1], NEWEST.strip(), written[-1], template.end]
    return public.opening + indent("\n".join(body), "    ") + "\n"


def _fill_in(text: str, twist: Twist, public: _Public) -> str:
    x = twist.x
    known = {name: [t.inputs[n] for t in public.tests] for n, name in enumerate(public.parameters)}
    values: dict[str, Any] = {**known, "x": x}
    if isinstance(x, int):
        values |= {"less": x - 1, "parity": x % 2}
    elif x:
        values["first"] = x[0]
    return text.format(**values)


def _only_the_visible_tests(public: _Public) -> str:
    """Knows the 2 answers on screen and nothing else, so it always fails somewhere."""
    lines = []
    for test in public.tests:
        pairs = zip(public.parameters, test.inputs, strict=True)
        matches = " and ".join(f"{name} == {value!r}" for name, value in pairs)
        lines.append(f"if {matches}:\n    return {test.answer!r}")
    return public.opening + NEWEST + indent("\n".join([*lines, "return None"]), "    ") + "\n"


def _is_convincing(name: str, code: str, visible: Sequence[Test], by_now: Sequence[Test]) -> bool:
    """Whether it passes both visible tests, but not everything that correct code passes by now."""
    function = _load(name, code)
    return all(_passes(function, test) for test in visible) and not all(
        _passes(function, test) for test in by_now
    )


def _passes(function: Callable[..., Any], test: Test) -> bool:
    try:
        return is_correct(function(*test.inputs), test.answer)
    except Exception:  # Crashing is one way to be wrong
        return False


def _load(name: str, code: str) -> Callable[..., Any]:
    """Only for code made from our own templates. Player code must never get here."""
    names: dict[str, Any] = {}
    exec(code, names)  # noqa: S102 - imwong's own code, with nothing from players in it
    function: Callable[..., Any] = names[name]
    return function
