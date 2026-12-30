"""Keep the guests, their seats and their interviews in Postgres."""

import datetime
from typing import Final
import uuid

from psycopg import errors
from psycopg import rows
from psycopg.types import json

from src.io.readers import session_reader
from src.io.schemas import names
from src.io.schemas import sessions

# Forget a browser that has not come back in this time. It is longer than the
# life of a room, so that nobody loses the seat in the middle of a match.
GUEST_LIFE: Final = datetime.timedelta(hours=12)

_CREATE_GUEST: Final = """
    INSERT INTO live.guests (id, cookie_hash, language, expires_at)
    VALUES (%s, %s, %s, now() + %s)
"""
_FIND_GUEST: Final = """
    UPDATE live.guests SET expires_at = now() + %s
    WHERE cookie_hash = %s AND expires_at > now()
    RETURNING id, language, cookie_hash
"""
_SAVE_LANGUAGE: Final = "UPDATE live.guests SET language = %s WHERE id = %s"
# Lock the room while its seats change. Without it, somebody could enter while
# the last player leaves, or while the match starts.
_LOCK_WAITING_ROOM: Final = """
    SELECT 1 FROM live.rooms
    WHERE id = %s AND status = 'waiting' AND expires_at > now() FOR UPDATE
"""
_LOCK_ROOM_OF_SEAT: Final = """
    SELECT id FROM live.rooms
    WHERE id = (SELECT room_id FROM live.seats WHERE id = %s) FOR UPDATE
"""
_ADD_SEAT: Final = """
    INSERT INTO live.seats (id, room_id, guest_id, name, color, is_host)
    VALUES (%s, %s, %s, %s, %s, %s)
"""
_REMOVE_SEAT: Final = "DELETE FROM live.seats WHERE id = %s RETURNING is_host"
_CHOOSE_NEXT_HOST: Final = """
    UPDATE live.seats SET is_host = true
    WHERE id = (
        SELECT id FROM live.seats WHERE room_id = %s
        ORDER BY joined_at, id LIMIT 1
    )
"""
_DELETE_EMPTY_ROOM: Final = """
    DELETE FROM live.rooms r WHERE id = %s
    AND NOT EXISTS (SELECT 1 FROM live.seats s WHERE s.room_id = r.id)
"""
_SAVE_INTERVIEW: Final = """
    INSERT INTO live.interviews (seat_id, answers) VALUES (%s, %s)
    ON CONFLICT (seat_id)
    DO UPDATE SET answers = excluded.answers, accepted_at = now()
"""


class SessionRepository(session_reader.SessionReader):
    """Keep the guests in Postgres. See `interfaces.SessionRepository`."""

    async def create_guest(
        self, cookie_hash: bytes, language: names.Language
    ) -> sessions.Guest:
        """Create a guest.

        Args:
            cookie_hash: Hash of the new cookie.
            language: Language of the player.

        Returns:
            The guest.
        """
        guest = sessions.Guest(uuid.uuid4(), language, cookie_hash)
        async with self._pool.connection() as connection:
            await connection.execute(
                _CREATE_GUEST, (guest.id, cookie_hash, language, GUEST_LIFE)
            )
        return guest

    async def find_guest(self, cookie_hash: bytes) -> sessions.Guest | None:
        """Find a guest that has not expired, and extend its life.

        Args:
            cookie_hash: Hash of the cookie.

        Returns:
            The guest, or nothing.
        """
        async with (
            self._pool.connection() as connection,
            connection.cursor(
                row_factory=rows.class_row(sessions.Guest)
            ) as cursor,
        ):
            await cursor.execute(_FIND_GUEST, (GUEST_LIFE, cookie_hash))
            return await cursor.fetchone()

    async def save_language(
        self, guest_id: uuid.UUID, language: names.Language
    ) -> None:
        """Save the language that a player has just chosen.

        Args:
            guest_id: Guest.
            language: The new one.
        """
        async with self._pool.connection() as connection:
            await connection.execute(_SAVE_LANGUAGE, (language, guest_id))

    async def add_seat(self, seat: sessions.Seat) -> None:
        """Give a seat to a guest.

        Args:
            seat: The seat.

        Raises:
            SeatTakenError: If the guest, the name or the color has one, or if
                the room does not wait for players anymore.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(
                _LOCK_WAITING_ROOM, (seat.room_id,)
            )
            if await cursor.fetchone() is None:
                raise sessions.SeatTakenError
            try:
                await connection.execute(
                    _ADD_SEAT,
                    (
                        seat.id,
                        seat.room_id,
                        seat.guest_id,
                        seat.name,
                        seat.color,
                        seat.is_host,
                    ),
                )
            except errors.UniqueViolation:
                # Leave the cause out: its text has the name of the player.
                raise sessions.SeatTakenError from None

    async def remove_seat(self, seat_id: uuid.UUID) -> None:
        """Remove a seat with its interview.

        The next player becomes the host, and an empty room is deleted.

        Args:
            seat_id: Seat.
        """
        async with self._pool.connection() as connection:
            cursor = await connection.execute(_LOCK_ROOM_OF_SEAT, (seat_id,))
            room = await cursor.fetchone()
            cursor = await connection.execute(_REMOVE_SEAT, (seat_id,))
            removed = await cursor.fetchone()
            if room is None or removed is None:
                return
            if removed[0]:
                await connection.execute(_CHOOSE_NEXT_HOST, room)
            await connection.execute(_DELETE_EMPTY_ROOM, room)

    async def save_interview(
        self, seat_id: uuid.UUID, interview: sessions.Interview
    ) -> None:
        """Save the interview of a seat, or replace it.

        Args:
            seat_id: Seat.
            interview: Answers.
        """
        answers = json.Jsonb(list(interview.answers))
        async with self._pool.connection() as connection:
            await connection.execute(_SAVE_INTERVIEW, (seat_id, answers))
