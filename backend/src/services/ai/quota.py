"""Set apart the calls of a match before it starts, or explain why not."""

import datetime
from typing import Final
import uuid

from src.config import settings
from src.io.schemas import http
from src.services.ai import ports

# Estimate what an AI spends, to know how many can play at the same time.
_CALLS_PER_MINUTE_OF_AN_AI: Final = 6
# Cover the longest match, with its interview and a pause.
_DURATION: Final = datetime.timedelta(minutes=45)
_DAY: Final = datetime.timedelta(days=1)
_MS_PER_S = 1000


def _find_next_day_ms(now: datetime.datetime) -> int:
    """Find when the provider starts to count again: at midnight of UTC.

    Args:
        now: Current time, in UTC.

    Returns:
        Milliseconds since 1970.
    """
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return int((midnight + _DAY).timestamp() * _MS_PER_S)


class QuotaKeeper:
    """Reserve the calls of each match."""

    def __init__(
        self,
        ledger: ports.CallLedger,
        counter: ports.CallCounter,
        llm_settings: settings.LlmSettings,
    ) -> None:
        """Create the keeper.

        Args:
            ledger: Count that every process shares.
            counter: Count of the provider.
            llm_settings: Limits.
        """
        self._ledger = ledger
        self._counter = counter
        self._max_per_ai = llm_settings.max_per_ai
        self._max_ais = (
            llm_settings.max_per_minute // _CALLS_PER_MINUTE_OF_AN_AI
        )

    async def reserve(
        self, room_id: uuid.UUID, ais: int
    ) -> http.QuotaProblem | None:
        """Reserve every call of a match, just before it starts.

        Args:
            room_id: Room of the match.
            ais: AIs of the match. Without any, there is nothing to reserve.

        Returns:
            Nothing when the match can start, or why it cannot.
        """
        if not ais:
            return None
        found = await self._ledger.reserve(
            room_id,
            calls=ais * self._max_per_ai,
            ais=ais,
            max_ais=self._max_ais,
            provider_calls_left=await self._counter.count_calls_left(),
            duration=_DURATION,
        )
        if found.is_granted:
            return None
        by_day = found.calls_left // self._max_per_ai
        by_pace = max(0, self._max_ais - found.busy_ais)
        next_day_ms = _find_next_day_ms(datetime.datetime.now(datetime.UTC))
        if by_day < ais:
            return http.QuotaProblem(
                reason="day",
                max_ais=min(by_day, by_pace),
                retry_at_ms=next_day_ms,
            )
        return http.QuotaProblem(
            reason="pace",
            max_ais=by_pace,
            retry_at_ms=found.frees_at_ms or next_day_ms,
        )

    async def release(self, room_id: uuid.UUID) -> None:
        """Let go of what a match did not spend, when it ends or closes.

        Args:
            room_id: Room of the match.
        """
        await self._ledger.release(room_id)
