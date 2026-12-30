"""Define what the AI needs besides the shared interfaces."""

import datetime
from typing import Protocol
import uuid

from src.io.schemas import llm
from src.io.schemas import quota


class CallCounter(Protocol):
    """Tell how many calls the account has left, when the provider knows it."""

    async def count_calls_left(self) -> int | None:
        """Ask how many calls are left today.

        Returns:
            The calls, or nothing when there is no way to know it.
        """
        ...


class CallLedger(Protocol):
    """Count the calls of every process, and set apart those of each match."""

    async def spend(
        self, call_id: uuid.UUID, room_id: uuid.UUID, priority: llm.Priority
    ) -> quota.Permit:
        """Count a call before it is sent, if the limits allow it.

        Args:
            call_id: New identifier of the call.
            room_id: Room that pays with its reservation.
            priority: Order that the call had.

        Returns:
            Whether it can be sent, or how long to wait.
        """
        ...

    async def record(
        self, call_id: uuid.UUID, result: llm.LlmResult, duration_ms: int
    ) -> None:
        """Save how a call ended.

        Args:
            call_id: Identifier of the call.
            result: Result.
            duration_ms: Milliseconds that it took.
        """
        ...

    async def reserve(
        self,
        room_id: uuid.UUID,
        *,
        calls: int,
        ais: int,
        max_ais: int,
        provider_calls_left: int | None,
        duration: datetime.timedelta,
    ) -> quota.Reservation:
        """Set apart the calls of a match, replacing the ones it had.

        Args:
            room_id: Room of the match.
            calls: Calls of the whole match.
            ais: AIs of the match.
            max_ais: AIs that can play at the same time in every room.
            provider_calls_left: Calls that the provider says are left today,
                when it says it.
            duration: Time until they are free again.

        Returns:
            Whether there were enough, and what is left when there were not.
        """
        ...

    async def release(self, room_id: uuid.UUID) -> None:
        """Let go of the calls that a match did not spend.

        Args:
            room_id: Room of the match.
        """
        ...
