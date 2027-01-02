"""Define what the services need from the outside.

The adapters do not import this module: they only have to match it. That is what
lets a test, or another provider, take their place.
"""

import datetime
from typing import Any
from typing import Protocol
import uuid

from src.io.schemas import llm
from src.io.schemas import names
from src.io.schemas import sessions


class LlmProvider(Protocol):
    """Talk to a language model."""

    async def complete(self, request: llm.ChatRequest) -> llm.ChatReply:
        """Ask for the next message of a conversation.

        Args:
            request: Conversation and limits.

        Returns:
            The answer.

        Raises:
            LlmError: If there is no usable answer in time.
        """
        ...


class LlmGate(Protocol):
    """Let every room share the limits of the provider without colliding.

    It is the only caller of `LlmProvider`: it orders the calls by priority,
    counts them and drops the ones that come too late.
    """

    async def ask(self, call: llm.LlmCall) -> llm.LlmResult:
        """Wait for a turn and call the model.

        Args:
            call: What to ask, for whom and until when.

        Returns:
            The result. It never raises: a failure is a result too.
        """
        ...


class SessionRepository(Protocol):
    """Keep the guests, their seats and their interviews."""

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
        ...

    async def find_guest(self, cookie_hash: bytes) -> sessions.Guest | None:
        """Find a guest that has not expired, and extend its life.

        Args:
            cookie_hash: Hash of the cookie.

        Returns:
            The guest, or nothing.
        """
        ...

    async def save_language(
        self, guest_id: uuid.UUID, language: names.Language
    ) -> None:
        """Save the language that a player has just chosen.

        Args:
            guest_id: Guest.
            language: The new one.
        """
        ...

    async def add_seat(self, seat: sessions.Seat) -> None:
        """Give a seat to a guest.

        Args:
            seat: The seat.

        Raises:
            SeatTakenError: If the guest, the name or the color has one, or if
                the room does not wait for players anymore.
        """
        ...

    async def find_seat(self, guest_id: uuid.UUID) -> sessions.Seat | None:
        """Find the only seat of a guest.

        Args:
            guest_id: Guest.

        Returns:
            The seat, or nothing.
        """
        ...

    async def list_seats(self, room_id: uuid.UUID) -> tuple[sessions.Seat, ...]:
        """List the seats of a room.

        Args:
            room_id: Room.

        Returns:
            The seats, in order of arrival.
        """
        ...

    async def remove_seat(self, seat_id: uuid.UUID) -> None:
        """Remove a seat with its interview.

        When it was the one of the host, the next player in order of arrival
        becomes the host. When it was the last one, the room is deleted. All of
        it happens at once, so that nobody enters a room without a host.

        Args:
            seat_id: Seat.
        """
        ...

    async def save_interview(
        self, seat_id: uuid.UUID, interview: sessions.Interview
    ) -> None:
        """Save the interview of a seat, or replace it.

        Args:
            seat_id: Seat.
            interview: Answers.
        """
        ...

    async def read_interview(
        self, seat_id: uuid.UUID
    ) -> sessions.Interview | None:
        """Read the interview of a seat.

        Args:
            seat_id: Seat.

        Returns:
            The interview, or nothing.
        """
        ...

    async def list_interviewed(
        self, room_id: uuid.UUID
    ) -> frozenset[uuid.UUID]:
        """List who finished the interview, without reading any answer.

        Args:
            room_id: Room.

        Returns:
            The seats with an interview.
        """
        ...


class RoomRepository(Protocol):
    """Keep the rooms, and let a single process write in each one."""

    async def create(self, room: sessions.Room) -> None:
        """Save a new room.

        Args:
            room: The room.

        Raises:
            CodeTakenError: If another room has the same code.
        """
        ...

    async def find(self, room_id: uuid.UUID) -> sessions.Room | None:
        """Find the room of a seat, whether it waits or plays.

        Args:
            room_id: Room.

        Returns:
            The room, or nothing.
        """
        ...

    async def find_by_code(self, code: str) -> sessions.Room | None:
        """Find a room that waits for players.

        Args:
            code: Short code.

        Returns:
            The room, or nothing.
        """
        ...

    async def find_by_invite(self, invite_hash: bytes) -> sessions.Room | None:
        """Find a room by its link.

        Args:
            invite_hash: Hash of the token.

        Returns:
            The room, or nothing.
        """
        ...

    async def save_options(
        self, room_id: uuid.UUID, lives: int, ais: int
    ) -> None:
        """Save what the host chose, while the room waits.

        Args:
            room_id: Room.
            lives: Lives of each player.
            ais: AIs of the match.
        """
        ...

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
        ...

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
        ...

    async def save_state(
        self,
        lease: sessions.Lease,
        state: dict[str, Any],
        life_left: datetime.timedelta,
    ) -> bool:
        """Save the match.

        The first time, the room stops waiting for players and frees its code.

        Args:
            lease: Current permission.
            state: State, ready for JSON.
            life_left: Time that the room stays open if nobody does anything.

        Returns:
            Whether it was saved. When it was not, another process has the room
            and this one must let it go.
        """
        ...

    async def release(self, lease: sessions.Lease) -> None:
        """Let another process take the room now.

        Args:
            lease: Current permission.
        """
        ...

    async def open_again(self, lease: sessions.Lease, code: str) -> bool:
        """Forget a finished match, so that the room waits for another one.

        The seats, the interviews, the options and the link stay. The room gets
        a whole life again, and no process has it.

        Args:
            lease: Current permission.
            code: New short code.

        Returns:
            Whether the room still belonged to this process.

        Raises:
            CodeTakenError: If another room has the same code.
        """
        ...

    async def find_life_left(
        self, room_id: uuid.UUID
    ) -> datetime.timedelta | None:
        """Find how long a room stays open if nobody does anything.

        Args:
            room_id: Room.

        Returns:
            The time, or nothing when the room does not exist anymore.
        """
        ...

    async def extend_life(self, room_id: uuid.UUID) -> None:
        """Count the quiet time of a room again, from now.

        Args:
            room_id: Room.
        """
        ...

    async def delete(self, room_id: uuid.UUID) -> None:
        """Delete a room with its seats and interviews.

        Args:
            room_id: Room.
        """
        ...

    async def delete_expired(self) -> int:
        """Delete the rooms and the guests whose time has passed.

        Returns:
            How many rooms were deleted.
        """
        ...
