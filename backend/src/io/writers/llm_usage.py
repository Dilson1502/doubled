"""Count in Postgres the calls to the model, and set apart those of a match.

Every process shares the count, so a new one and the one it replaces respect
the same limits. The rows hold no texts and do not say which room called.
"""

import datetime
from typing import Any
from typing import Final
import uuid

import psycopg
from psycopg import rows
import psycopg_pool

from src.io.schemas import llm
from src.io.schemas import quota

type Pool = psycopg_pool.AsyncConnectionPool[
    psycopg.AsyncConnection[rows.TupleRow]
]

# Let one process at a time count and write. The number only has to be unique.
_LOCK_KEY: Final = 7_106_401
_LOCK = "SELECT pg_advisory_xact_lock(%s)"

# Read the clock after the lock: the one of the transaction is from before it.
_COUNT_CALLS = """
    SELECT
        count(*) FILTER (WHERE sent_at > clock.now - interval '60 seconds'),
        count(*) FILTER (
            WHERE sent_at >= date_trunc('day', clock.now, 'UTC')
        ),
        extract(epoch FROM min(sent_at) FILTER (
            WHERE sent_at > clock.now - interval '60 seconds'
        ) + interval '60 seconds' - clock.now)
    FROM (SELECT clock_timestamp() AS now) AS clock
    LEFT JOIN game.llm_calls ON model = %s
        AND sent_at > clock.now - interval '25 hours'
    GROUP BY clock.now
"""
_SPEND_RESERVED = """
    UPDATE live.llm_reservations SET calls = calls - 1
    WHERE room_id = %s AND calls > 0 AND expires_at > clock_timestamp()
"""
_INSERT_CALL = """
    INSERT INTO game.llm_calls (id, sent_at, model, priority)
    VALUES (%s, clock_timestamp(), %s, %s)
"""
_FINISH_CALL = """
    UPDATE game.llm_calls
    SET outcome = %s, duration_ms = %s, input_tokens = %s, output_tokens = %s
    WHERE id = %s
"""
_COUNT_RESERVED = """
    SELECT coalesce(sum(calls), 0), coalesce(sum(ais), 0),
        extract(epoch FROM min(expires_at)) * 1000
    FROM live.llm_reservations
    WHERE room_id <> %s AND expires_at > clock_timestamp()
"""
_SAVE_RESERVATION = """
    INSERT INTO live.llm_reservations (room_id, calls, ais, expires_at)
    VALUES (%s, %s, %s, clock_timestamp() + %s)
    ON CONFLICT (room_id) DO UPDATE SET calls = excluded.calls,
        ais = excluded.ais, expires_at = excluded.expires_at
"""
_DELETE_RESERVATION = "DELETE FROM live.llm_reservations WHERE room_id = %s"


async def _read_row(
    connection: psycopg.AsyncConnection[rows.TupleRow],
    query: str,
    values: tuple[Any, ...],
) -> rows.TupleRow:
    """Run a query that always gives one row.

    Args:
        connection: Open connection.
        query: Text of the query, a constant of this module.
        values: Its values.

    Returns:
        The row.

    Raises:
        LookupError: If there is none.
    """
    cursor = await connection.execute(query.encode(), values)
    row = await cursor.fetchone()
    if row is None:
        raise LookupError("the query gave no row")
    return row


class LlmUsageWriter:
    """Keep the count of the calls and the reservations of the matches."""

    def __init__(self, pool: Pool, limits: quota.CallLimits) -> None:
        """Create the writer.

        Args:
            pool: Connections to Postgres.
            limits: Limits that every room shares.
        """
        self._pool = pool
        self._limits = limits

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
        async with self._pool.connection() as connection:
            await connection.execute(_LOCK, (_LOCK_KEY,))
            minute, day, wait_s = await _read_row(
                connection, _COUNT_CALLS, (self._limits.model,)
            )
            if day >= self._limits.per_day:
                return quota.Permit(is_granted=False)
            if minute >= self._limits.per_minute:
                return quota.Permit(
                    is_granted=False, retry_after_s=float(wait_s or 0)
                )
            spent = await connection.execute(_SPEND_RESERVED, (room_id,))
            if not spent.rowcount:
                return quota.Permit(is_granted=False)
            await connection.execute(
                _INSERT_CALL, (call_id, self._limits.model, priority)
            )
        return quota.Permit(is_granted=True)

    async def record(
        self, call_id: uuid.UUID, result: llm.LlmResult, duration_ms: int
    ) -> None:
        """Save how a call ended, without its texts.

        Args:
            call_id: Identifier of the call.
            result: Result.
            duration_ms: Milliseconds that it took.
        """
        reply = result.reply
        async with self._pool.connection() as connection:
            await connection.execute(
                _FINISH_CALL,
                (
                    result.outcome,
                    duration_ms,
                    reply.input_tokens if reply else None,
                    reply.output_tokens if reply else None,
                    call_id,
                ),
            )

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
        async with self._pool.connection() as connection:
            await connection.execute(_LOCK, (_LOCK_KEY,))
            _, day, _ = await _read_row(
                connection, _COUNT_CALLS, (self._limits.model,)
            )
            reserved, busy_ais, frees_at_ms = await _read_row(
                connection, _COUNT_RESERVED, (room_id,)
            )
            left = self._limits.per_day - day
            if provider_calls_left is not None:
                left = min(left, provider_calls_left)
            left = max(0, left - reserved)
            is_granted = calls <= left and busy_ais + ais <= max_ais
            if is_granted:
                await connection.execute(
                    _SAVE_RESERVATION, (room_id, calls, ais, duration)
                )
        return quota.Reservation(
            is_granted=is_granted,
            calls_left=left,
            busy_ais=busy_ais,
            frees_at_ms=None if frees_at_ms is None else int(frees_at_ms),
        )

    async def release(self, room_id: uuid.UUID) -> None:
        """Let go of the calls that a match did not spend.

        Args:
            room_id: Room of the match.
        """
        async with self._pool.connection() as connection:
            await connection.execute(_DELETE_RESERVATION, (room_id,))
