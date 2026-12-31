"""Filter what a player sends before it reaches the room."""

import collections
from typing import Final

from src.io.schemas import actions

_SECOND_MS: Final = 1000
_MAX_ACTIONS: Final = 10
_MAX_LINES: Final = 1
# Remember this many actions, to ignore the ones that a browser repeats.
_MAX_REMEMBERED: Final = 100


class _Pace:
    """Limit how many times something happens in any second."""

    def __init__(self, limit: int) -> None:
        """Start without having counted anything.

        Args:
            limit: Times that are allowed in a second.
        """
        self._times: collections.deque[int] = collections.deque(maxlen=limit)
        self._limit = limit

    def has_room(self, now_ms: int) -> bool:
        """Tell whether it can happen once more now, and count it then.

        Args:
            now_ms: Current time.

        Returns:
            Whether it can.
        """
        is_full = len(self._times) == self._limit
        if is_full and now_ms - self._times[0] < _SECOND_MS:
            return False
        self._times.append(now_ms)
        return True


class Intake:
    """Remember what a player has sent, also after they come back."""

    def __init__(self) -> None:
        """Start without having received anything."""
        self._actions = _Pace(_MAX_ACTIONS)
        self._lines = _Pace(_MAX_LINES)
        self._ids: collections.deque[str] = collections.deque(
            maxlen=_MAX_REMEMBERED
        )

    def is_repeated(self, action: actions.ClientAction) -> bool:
        """Tell whether an action had already been accepted.

        Args:
            action: The action.

        Returns:
            Whether it had.
        """
        return action.id in self._ids

    def has_room(self, now_ms: int) -> bool:
        """Tell whether the player can send another message now.

        Args:
            now_ms: Current time.

        Returns:
            Whether they can. It counts the message then.
        """
        return self._actions.has_room(now_ms)

    def accept(self, action: actions.ClientAction, now_ms: int) -> bool:
        """Remember an action, unless the player talks too fast.

        Args:
            action: The action.
            now_ms: Current time.

        Returns:
            Whether the room can receive it.
        """
        is_line = isinstance(action, actions.Talk)
        if is_line and not self._lines.has_room(now_ms):
            return False
        self._ids.append(action.id)
        return True
