"""Chooses what the PM says. The rules are in docs/09-pm-messages.md."""

import random

from app.config import PmChances
from app.packs import CompanyName
from app.pm._lines import LINES, Line, Moment


class Pm:
    """One match's PM, who never says the same thing twice."""

    def __init__(self, company: CompanyName, rng: random.Random, chances: PmChances) -> None:
        self._company = company
        self._rng = rng
        self._used: set[Line] = set()
        self._chances: dict[Moment, float] = {
            "bad_results": chances.results_comment,
            "good_results": chances.results_comment,
            "repair": chances.repair_line,
            "coding_callout": chances.coding_callout,
            "missing_interns": chances.missing_interns,
        }

    def say(self, moment: Moment) -> Line | None:
        """A new line for this moment, or None to stay quiet. Only optional moments can be quiet."""
        lines = LINES[moment]
        unused = [
            line
            for line in (*lines.get("shared", ()), *lines.get(self._company, ()))
            if line not in self._used
        ]
        if not unused or self._rng.random() >= self._chances.get(moment, 1):
            return None
        line = self._rng.choice(unused)
        self._used.add(line)
        return line
