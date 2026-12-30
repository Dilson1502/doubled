"""Count how many times something was tried, to stop at a limit."""

import collections
from collections.abc import Callable
import time


class AttemptLimiter:
    """Count the attempts of each address, and forget them all at once.

    It forgets instead of keeping the time of each attempt, so that the memory
    it takes has a limit too.
    """

    def __init__(
        self,
        limit: int,
        window_s: float,
        read_clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Start without attempts.

        Args:
            limit: Attempts that each address has in a window.
            window_s: Seconds until every attempt is forgotten.
            read_clock: Returns the current time, in seconds.
        """
        self._limit = limit
        self._window_s = window_s
        self._read_clock = read_clock
        self._started_at = read_clock()
        self._counts: collections.Counter[str] = collections.Counter()

    def is_blocked(self, address: str) -> bool:
        """Tell whether an address has no attempts left.

        Args:
            address: Address of the network.

        Returns:
            Whether it has to wait.
        """
        now = self._read_clock()
        if now - self._started_at >= self._window_s:
            self._started_at = now
            self._counts.clear()
        return self._counts[address] >= self._limit

    def record(self, address: str) -> None:
        """Count an attempt.

        Args:
            address: Address of the network.
        """
        self._counts[address] += 1
