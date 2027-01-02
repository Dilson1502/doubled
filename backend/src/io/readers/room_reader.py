"""Read the rooms."""

import datetime
from typing import Final
from typing import LiteralString
import uuid

from psycopg import rows

from src.io import postgres
from src.io.schemas import sessions

# Ignore the rooms that expired, even before they are deleted.
_SELECT: Final = """
    SELECT id, code, invite_hash, mode, lives, ais, status
    FROM live.rooms WHERE expires_at > now() AND
"""
_BY_ID: Final = _SELECT + " id = %s"
_BY_CODE: Final = _SELECT + " code = %s AND status = 'waiting'"
_BY_INVITE: Final = _SELECT + " invite_hash = %s"
_LIFE_LEFT: Final = """
    SELECT expires_at - clock_timestamp() FROM live.rooms
    WHERE id = %s AND expires_at > clock_timestamp()
"""


class RoomReader:
    """Read the rooms. See `RoomRepository`."""

    def __init__(self, pool: postgres.Pool) -> None:
        """Keep the connections.

        Args:
            pool: Connections to Postgres.
        """
        self._pool = pool

    async def find(self, room_id: uuid.UUID) -> sessions.Room | None:
        """Find the room of a seat, whether it waits or plays.

        Args:
            room_id: Room.

        Returns:
            The room, or nothing.
        """
        return await self._find_one(_BY_ID, room_id)

    async def find_by_code(self, code: str) -> sessions.Room | None:
        """Find a room that waits for players.

        Args:
            code: Short code.

        Returns:
            The room, or nothing.
        """
        return await self._find_one(_BY_CODE, code)

    async def find_by_invite(self, invite_hash: bytes) -> sessions.Room | None:
        """Find a room by its link.

        Args:
            invite_hash: Hash of the token.

        Returns:
            The room, or nothing.
        """
        return await self._find_one(_BY_INVITE, invite_hash)

    async def find_life_left(
        self, room_id: uuid.UUID
    ) -> datetime.timedelta | None:
        """Find how long a room stays open if nobody does anything.

        Args:
            room_id: Room.

        Returns:
            The time, or nothing when the room does not exist anymore.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(_LIFE_LEFT, (room_id,))
            row = await cursor.fetchone()
        return row[0] if row else None

    async def _find_one(
        self, query: LiteralString, key: uuid.UUID | str | bytes
    ) -> sessions.Room | None:
        """Find a room with one of the queries.

        Args:
            query: Query with a single parameter.
            key: Its value.

        Returns:
            The room, or nothing.
        """
        async with (
            self._pool.connection() as connection,
            connection.cursor(
                row_factory=rows.class_row(sessions.Room)
            ) as cursor,
        ):
            await cursor.execute(query, (key,))
            return await cursor.fetchone()
