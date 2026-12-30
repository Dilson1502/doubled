"""Read the seats and their interviews."""

from typing import Final
import uuid

from psycopg import rows

from src.io import postgres
from src.io.schemas import sessions

_FIND_SEAT: Final = """
    SELECT s.id, s.room_id, s.guest_id, s.name, s.color, s.is_host
    FROM live.seats s JOIN live.rooms r ON r.id = s.room_id
    WHERE s.guest_id = %s AND r.expires_at > now()
"""
_LIST_SEATS: Final = """
    SELECT id, room_id, guest_id, name, color, is_host
    FROM live.seats WHERE room_id = %s ORDER BY joined_at, id
"""
_READ_INTERVIEW: Final = (
    "SELECT answers FROM live.interviews WHERE seat_id = %s"
)
_LIST_INTERVIEWED: Final = """
    SELECT i.seat_id
    FROM live.interviews i JOIN live.seats s ON s.id = i.seat_id
    WHERE s.room_id = %s
"""


class SessionReader:
    """Read the seats of the guests. See `SessionRepository`."""

    def __init__(self, pool: postgres.Pool) -> None:
        """Keep the connections.

        Args:
            pool: Connections to Postgres.
        """
        self._pool = pool

    async def find_seat(self, guest_id: uuid.UUID) -> sessions.Seat | None:
        """Find the only seat of a guest, in a room that has not expired.

        Args:
            guest_id: Guest.

        Returns:
            The seat, or nothing.
        """
        async with (
            self._pool.connection() as connection,
            connection.cursor(
                row_factory=rows.class_row(sessions.Seat)
            ) as cursor,
        ):
            await cursor.execute(_FIND_SEAT, (guest_id,))
            return await cursor.fetchone()

    async def list_seats(self, room_id: uuid.UUID) -> tuple[sessions.Seat, ...]:
        """List the seats of a room.

        Args:
            room_id: Room.

        Returns:
            The seats, in order of arrival.
        """
        async with (
            self._pool.connection() as connection,
            connection.cursor(
                row_factory=rows.class_row(sessions.Seat)
            ) as cursor,
        ):
            await cursor.execute(_LIST_SEATS, (room_id,))
            return tuple(await cursor.fetchall())

    async def read_interview(
        self, seat_id: uuid.UUID
    ) -> sessions.Interview | None:
        """Read the interview of a seat.

        Args:
            seat_id: Seat.

        Returns:
            The interview, or nothing.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(_READ_INTERVIEW, (seat_id,))
            row = await cursor.fetchone()
        return sessions.Interview(tuple(row[0])) if row else None

    async def list_interviewed(
        self, room_id: uuid.UUID
    ) -> frozenset[uuid.UUID]:
        """List who finished the interview, without reading any answer.

        Args:
            room_id: Room.

        Returns:
            The seats with an interview.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(_LIST_INTERVIEWED, (room_id,))
            return frozenset(row[0] for row in await cursor.fetchall())
