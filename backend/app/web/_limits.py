from collections import deque
from collections.abc import Callable


class RateLimit:
    """Allows each key a number of events within a period, such as 10 per minute."""

    def __init__(self, most: int, period: float, clock: Callable[[], float]) -> None:
        self._most = most
        self._period = period
        self._clock = clock
        self._events: dict[str, deque[float]] = {}

    def reached(self, key: str) -> bool:
        self.forget_old()
        return len(self._events.get(key, ())) >= self._most

    def record(self, key: str) -> None:
        self._events.setdefault(key, deque()).append(self._clock())

    def forget_old(self) -> None:
        """Drop everything outside the period, so IP addresses aren't kept."""
        cutoff = self._clock() - self._period
        for key, times in list(self._events.items()):
            while times and times[0] <= cutoff:
                times.popleft()
            if not times:
                del self._events[key]
