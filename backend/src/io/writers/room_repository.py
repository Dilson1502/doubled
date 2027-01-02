"""Keep the rooms in Postgres."""

import datetime
from typing import Any
from typing import Final
from typing import LiteralString
import uuid

from psycopg import errors
from psycopg.types import json

from src.io import postgres
from src.io.readers import room_reader
from src.io.schemas import sessions

_CREATE: Final = """
    INSERT INTO live.rooms
        (id, code, invite_hash, mode, lives, ais, status, expires_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, now() + %s)
"""
_SAVE_OPTIONS: Final = """
    UPDATE live.rooms SET lives = %s, ais = %s
    WHERE id = %s AND status = 'waiting'
"""
_CLAIM: Final = """
    UPDATE live.rooms
    SET owner = %s, epoch = epoch + 1, lease_until = now() + %s
    WHERE id = %s AND expires_at > now()
        AND (owner IS NULL OR lease_until < now())
    RETURNING epoch, state
"""
# Write only as the current owner, so that an old process cannot overwrite what
# the new one saved.
_RENEW: Final = """
    UPDATE live.rooms SET lease_until = now() + %s
    WHERE id = %s AND owner = %s AND epoch = %s
"""
_SAVE_STATE: Final = """
    UPDATE live.rooms
    SET state = %s, status = 'playing', code = NULL, expires_at = now() + %s
    WHERE id = %s AND owner = %s AND epoch = %s
"""
_RELEASE: Final = """
    UPDATE live.rooms SET owner = NULL, lease_until = NULL
    WHERE id = %s AND owner = %s AND epoch = %s
"""
# Keep the epoch, so that the next match has a higher one.
_OPEN_AGAIN: Final = """
    UPDATE live.rooms
    SET status = 'waiting', code = %s, state = NULL, owner = NULL,
        lease_until = NULL, expires_at = now() + %s
    WHERE id = %s AND owner = %s AND epoch = %s
"""
_EXTEND_LIFE: Final = """
    UPDATE live.rooms SET expires_at = now() + %s
    WHERE id = %s AND expires_at > now()
"""
_DELETE: Final = "DELETE FROM live.rooms WHERE id = %s"
# Let the process that attends a room close it first, and tell its players.
_DELETE_EXPIRED_ROOMS: Final = """
    DELETE FROM live.rooms WHERE expires_at <= now() - interval '1 minute'
"""
_DELETE_EXPIRED_GUESTS: Final = (
    "DELETE FROM live.guests WHERE expires_at <= now()"
)


class RoomRepository(room_reader.RoomReader):
    """Keep the rooms in Postgres. See `interfaces.RoomRepository`."""

    def __init__(self, pool: postgres.Pool, life: datetime.timedelta) -> None:
        """Keep the connections.

        Args:
            pool: Connections to Postgres.
            life: Time that a room stays open if nobody does anything.
        """
        super().__init__(pool)
        self._life = life

    async def create(self, room: sessions.Room) -> None:
        """Save a new room.

        Args:
            room: The room.

        Raises:
            CodeTakenError: If another room has the same code.
        """
        values = (
            room.id,
            room.code,
            room.invite_hash,
            room.mode,
            room.lives,
            room.ais,
            room.status,
            self._life,
        )
        try:
            await self._write(_CREATE, values)
        except errors.UniqueViolation:
            raise sessions.CodeTakenError from None

    async def save_options(
        self, room_id: uuid.UUID, lives: int, ais: int
    ) -> None:
        """Save what the host chose, while the room waits.

        Args:
            room_id: Room.
            lives: Lives of each player.
            ais: AIs of the match.
        """
        await self._write(_SAVE_OPTIONS, (lives, ais, room_id))

    async def claim(
        self,
        room_id: uuid.UUID,
        owner: uuid.UUID,
        duration: datetime.timedelta,
    ) -> sessions.ClaimedRoom | None:
        """Take a room that is free or whose owner stopped renewing it.

        Args:
            room_id: Room.
            owner: This process.
            duration: Time until it must be renewed.

        Returns:
            The room, or nothing when another process has it.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(
                _CLAIM, (owner, duration, room_id)
            )
            row = await cursor.fetchone()
        if row is None:
            return None
        epoch, state = row
        return sessions.ClaimedRoom(
            sessions.Lease(room_id, owner, epoch), state
        )

    async def renew(
        self, lease: sessions.Lease, duration: datetime.timedelta
    ) -> bool:
        """Extend the permission to write.

        Args:
            lease: Current permission.
            duration: New time until it must be renewed.

        Returns:
            Whether the room still belongs to this process.
        """
        values = (duration, lease.room_id, lease.owner, lease.epoch)
        return await self._write(_RENEW, values) > 0

    async def save_state(
        self,
        lease: sessions.Lease,
        state: dict[str, Any],
        life_left: datetime.timedelta,
    ) -> bool:
        """Save the match. The first time, the room stops waiting for players.

        Args:
            lease: Current permission.
            state: State, ready for JSON.
            life_left: Time that the room stays open if nobody does anything.

        Returns:
            Whether it was saved.
        """
        values = (
            json.Jsonb(state),
            life_left,
            lease.room_id,
            lease.owner,
            lease.epoch,
        )
        return await self._write(_SAVE_STATE, values) > 0

    async def release(self, lease: sessions.Lease) -> None:
        """Let another process take the room now.

        Args:
            lease: Current permission.
        """
        await self._write(_RELEASE, (lease.room_id, lease.owner, lease.epoch))

    async def open_again(self, lease: sessions.Lease, code: str) -> bool:
        """Forget a finished match, so that the room waits for another one.

        Args:
            lease: Current permission.
            code: New short code.

        Returns:
            Whether the room still belonged to this process.

        Raises:
            CodeTakenError: If another room has the same code.
        """
        values = (code, self._life, lease.room_id, lease.owner, lease.epoch)
        try:
            return await self._write(_OPEN_AGAIN, values) > 0
        except errors.UniqueViolation:
            raise sessions.CodeTakenError from None

    async def extend_life(self, room_id: uuid.UUID) -> None:
        """Count the quiet time of a room again, from now.

        Args:
            room_id: Room.
        """
        await self._write(_EXTEND_LIFE, (self._life, room_id))

    async def delete(self, room_id: uuid.UUID) -> None:
        """Delete a room with its seats and interviews.

        Args:
            room_id: Room.
        """
        await self._write(_DELETE, (room_id,))

    async def delete_expired(self) -> int:
        """Delete the rooms and the guests whose time has passed.

        Returns:
            How many rooms were deleted.
        """
        rooms = await self._write(_DELETE_EXPIRED_ROOMS, ())
        await self._write(_DELETE_EXPIRED_GUESTS, ())
        return rooms

    async def _write(
        self, query: LiteralString, values: tuple[Any, ...]
    ) -> int:
        """Run a statement in a transaction of its own.

        Args:
            query: Statement.
            values: Its parameters.

        Returns:
            How many rows changed.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(query, values)
            return cursor.rowcount
