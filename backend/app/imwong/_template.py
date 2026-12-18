"""What imwong needs for each task: how to write it well, and how to write it badly."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Fix:
    """Ways to add one twist. Each is one or more lines of Python, without indentation.

    {x} is the twist's value. If it's a number, {less} is one lower and {parity} is 0 if it's even
    or 1 if it's odd. If it's text, {first} is its first letter.

    `narrow` only handles what the visible tests show. There, {qty} is the list of values that
    `qty` has in them, and the same goes for every other parameter.
    """

    right: str
    broad: tuple[str, ...]
    narrow: tuple[str, ...]


@dataclass(frozen=True)
class Template:
    start: str  # Before the twists
    end: str  # After them
    forgets: tuple[
        tuple[str, str], ...
    ]  # Parts of `start` or `end`, and a version that breaks them
    fixes: dict[str, Fix]  # By the twist's name
