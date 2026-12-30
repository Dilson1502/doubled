"""Define the guests, the seats and the rooms that Postgres keeps for a while.

The times come from the clock of Postgres, which every process shares.
"""

import dataclasses
from typing import Any
import uuid

from src.io.schemas import names


class SeatTakenError(Exception):
    """Report that the guest, the name or the color already has a seat.

    Report it too when the room stopped waiting for players.
    """


class CodeTakenError(Exception):
    """Report that another room already uses the short code."""


@dataclasses.dataclass(frozen=True)
class Guest:
    """Hold a browser, known by its cookie.

    Attributes:
        id: Identifier.
        language: Language that the player chose. Nobody else is told.
        cookie_hash: Hash of the cookie. The cookie itself is never stored.
    """

    id: uuid.UUID
    language: names.Language
    cookie_hash: bytes = dataclasses.field(repr=False)


@dataclasses.dataclass(frozen=True)
class Seat:
    """Hold the place of a guest in a room.

    Attributes:
        id: Identifier.
        room_id: Room.
        guest_id: Guest. Each one has a single seat.
        name: Name of the player.
        color: Color of the player.
        is_host: Whether the player can start the match.
    """

    id: uuid.UUID
    room_id: uuid.UUID
    guest_id: uuid.UUID
    name: str = dataclasses.field(repr=False)
    color: names.Color
    is_host: bool


@dataclasses.dataclass(frozen=True)
class Interview:
    """Hold what a player answered.

    Attributes:
        answers: One per question, in order. Never log them.
    """

    answers: tuple[str, ...] = dataclasses.field(repr=False)


@dataclasses.dataclass(frozen=True)
class Room:
    """Hold a room before anybody plays.

    Attributes:
        id: Identifier. It never leaves the server.
        code: Short code, or nothing once the match starts.
        invite_hash: Hash of the token of the link.
        mode: Mode of the match.
        lives: Lives of each player.
        ais: AIs of the match.
        status: Whether it waits, plays or is closed.
    """

    id: uuid.UUID
    code: str | None
    invite_hash: bytes = dataclasses.field(repr=False)
    mode: names.Mode
    lives: int
    ais: int
    status: names.RoomStatus


@dataclasses.dataclass(frozen=True)
class Lease:
    """Hold the permission of a process to write in a room.

    Attributes:
        room_id: Room.
        owner: Process.
        epoch: Number that grows each time a process takes the room.
    """

    room_id: uuid.UUID
    owner: uuid.UUID
    epoch: int


@dataclasses.dataclass(frozen=True)
class ClaimedRoom:
    """Hold a room that this process has just taken.

    Attributes:
        lease: Permission to write.
        state: Last saved state of the match, or nothing before it starts.
    """

    lease: Lease
    state: dict[str, Any] | None = dataclasses.field(repr=False)
