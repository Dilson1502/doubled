"""Test the count of the calls in Postgres. They need the migrated database."""

import asyncio
from collections.abc import Awaitable
from collections.abc import Callable
import datetime
import os
import uuid

import psycopg_pool
import pytest

from src.io.schemas import llm
from src.io.schemas import quota
from src.io.writers import llm_usage

_URL = os.environ.get("DATABASE_URL", "")
_HOUR = datetime.timedelta(hours=1)
_PER_MINUTE = 5
_PER_DAY = 12

pytestmark = pytest.mark.skipif(not _URL, reason="there is no database")

type _Pool = llm_usage.Pool
type _Test = Callable[[llm_usage.LlmUsageWriter, _Pool, str], Awaitable[None]]


def _run(test: _Test) -> None:
    """Run a test with a model of its own, and delete what it wrote.

    Args:
        test: What to do with the writer, the pool and the name of the model.
    """
    model = f"test-{uuid.uuid4()}"

    async def run() -> None:
        """Open the pool inside of the loop."""
        async with psycopg_pool.AsyncConnectionPool(_URL, open=False) as pool:
            limits = quota.CallLimits(model, _PER_MINUTE, _PER_DAY)
            try:
                await test(llm_usage.LlmUsageWriter(pool, limits), pool, model)
            finally:
                async with pool.connection() as connection:
                    await connection.execute(
                        "DELETE FROM live.rooms WHERE code = %s", (model,)
                    )
                    await connection.execute(
                        "DELETE FROM game.llm_calls WHERE model = %s", (model,)
                    )

    asyncio.run(run())


async def _create_room(pool: _Pool, code: str | None = None) -> uuid.UUID:
    """Save a room.

    Args:
        pool: Connections.
        code: Code, to delete it later.

    Returns:
        Its identifier.
    """
    room_id = uuid.uuid4()
    async with pool.connection() as connection:
        await connection.execute(
            "INSERT INTO live.rooms (id, code, invite_hash, mode, lives, ais,"
            " expires_at) VALUES (%s, %s, %s, 'group', 2, 1, now())",
            (room_id, code, room_id.bytes),
        )
    return room_id


async def _reserve(
    writer: llm_usage.LlmUsageWriter,
    room_id: uuid.UUID,
    calls: int,
    left: int | None = None,
    max_ais: int = 100,
) -> quota.Reservation:
    """Reserve calls for one AI.

    Args:
        writer: Writer.
        room_id: Room.
        calls: Calls.
        left: Calls that the provider says are left.
        max_ais: AIs at the same time.

    Returns:
        The reservation.
    """
    return await writer.reserve(
        room_id,
        calls=calls,
        ais=1,
        max_ais=max_ais,
        provider_calls_left=left,
        duration=_HOUR,
    )


def test_two_processes_never_pass_the_minute_together() -> None:
    async def check(
        writer: llm_usage.LlmUsageWriter, pool: _Pool, model: str
    ) -> None:
        """Spend from two writers at the same time.

        Args:
            writer: First process.
            pool: Connections.
            model: Name of the model.
        """
        other = llm_usage.LlmUsageWriter(
            pool, quota.CallLimits(model, _PER_MINUTE, _PER_DAY)
        )
        room_id = await _create_room(pool, model)
        assert (await _reserve(writer, room_id, 10)).is_granted
        permits = await asyncio.gather(
            *(
                process.spend(uuid.uuid4(), room_id, 3)
                for process in (writer, other)
                for _ in range(5)
            )
        )
        assert sum(permit.is_granted for permit in permits) == _PER_MINUTE
        waits = [p.retry_after_s for p in permits if not p.is_granted]
        assert all(wait is not None and 50 < wait <= 60 for wait in waits)

    _run(check)


def test_a_match_cannot_spend_more_than_it_reserved() -> None:
    async def check(
        writer: llm_usage.LlmUsageWriter, pool: _Pool, model: str
    ) -> None:
        """Spend a reservation of two calls.

        Args:
            writer: Writer.
            pool: Connections.
            model: Name of the model.
        """
        room_id = await _create_room(pool, model)
        await _reserve(writer, room_id, 2)
        permits = [
            await writer.spend(uuid.uuid4(), room_id, 3) for _ in range(3)
        ]
        assert [permit.is_granted for permit in permits] == [True, True, False]
        assert permits[2].retry_after_s is None
        await writer.release(room_id)
        assert not (await writer.spend(uuid.uuid4(), room_id, 3)).is_granted

    _run(check)


def test_a_reservation_leaves_the_rest_for_the_others() -> None:
    async def check(
        writer: llm_usage.LlmUsageWriter, pool: _Pool, model: str
    ) -> None:
        """Reserve for two rooms.

        Args:
            writer: Writer.
            pool: Connections.
            model: Name of the model.
        """
        first = await _create_room(pool, model)
        second = await _create_room(pool)
        try:
            assert (await _reserve(writer, first, 8)).is_granted
            refused = await _reserve(writer, second, 8)
            assert not refused.is_granted
            assert refused.calls_left == _PER_DAY - 8
            assert refused.busy_ais == 1
            assert refused.frees_at_ms is not None
            # Reserve again for the same match: a rematch replaces the first.
            assert (await _reserve(writer, first, 9)).is_granted
            assert (await _reserve(writer, second, 3)).is_granted
            assert not (await _reserve(writer, second, 3, max_ais=1)).is_granted
            assert not (await _reserve(writer, second, 3, left=11)).is_granted
        finally:
            async with pool.connection() as connection:
                await connection.execute(
                    "DELETE FROM live.rooms WHERE id = %s", (second,)
                )

    _run(check)


def test_the_result_is_saved_and_the_calls_of_yesterday_do_not_count() -> None:
    async def check(
        writer: llm_usage.LlmUsageWriter, pool: _Pool, model: str
    ) -> None:
        """Save a result, and fill the day before.

        Args:
            writer: Writer.
            pool: Connections.
            model: Name of the model.
        """
        room_id = await _create_room(pool, model)
        async with pool.connection() as connection:
            await connection.execute(
                "INSERT INTO game.llm_calls (id, sent_at, model, priority)"
                " SELECT gen_random_uuid(), date_trunc('day', now(), 'UTC')"
                " - interval '5 minutes', %s, 3 FROM generate_series(1, 12)",
                (model,),
            )
        assert (await _reserve(writer, room_id, 12)).is_granted
        call_id = uuid.uuid4()
        await writer.spend(call_id, room_id, 2)
        reply = llm.ChatReply("private", model, 30, 4)
        await writer.record(call_id, llm.LlmResult("answered", reply), 250)
        async with pool.connection() as connection:
            cursor = await connection.execute(
                "SELECT priority, outcome, duration_ms, input_tokens,"
                " output_tokens FROM game.llm_calls WHERE id = %s",
                (call_id,),
            )
            assert await cursor.fetchone() == (2, "answered", 250, 30, 4)

    _run(check)
