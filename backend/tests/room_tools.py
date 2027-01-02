"""Run live rooms without a network, a model or Postgres."""

import asyncio
from collections.abc import Callable
import dataclasses
import datetime
import json
from typing import Any
import uuid

import pydantic

from src.config import rules
from src.config import settings
from src.io.schemas import events
from src.io.schemas import http
from src.io.schemas import llm
from src.io.schemas import names
from src.io.schemas import quota as quota_schemas
from src.io.schemas import sessions
from src.io.schemas import views
from src.services.ai import quota
from src.services.lobby import lobby as lobbies
from src.services.rooms import connection as connections
from src.services.rooms import game as games
from src.services.rooms import hub as hubs
from src.services.rooms import live_room

_WAIT_S = 8.0
_EVENTS: pydantic.TypeAdapter[events.ServerEvent] = pydantic.TypeAdapter(
    events.ServerEvent
)


@dataclasses.dataclass
class _Row:
    """Hold a room as the table does."""

    room: sessions.Room
    owner: uuid.UUID | None = None
    epoch: int = 0
    lease_until_ms: int = 0
    expires_at_ms: int = 0
    state: str | None = None


class Tables:
    """Keep in memory what Postgres keeps, for one or several processes."""

    def __init__(self) -> None:
        """Start empty."""
        self.rows: dict[uuid.UUID, _Row] = {}
        self.guests: dict[bytes, sessions.Guest] = {}
        self.seats: list[sessions.Seat] = []
        self.interviews: dict[uuid.UUID, sessions.Interview] = {}
        self.is_down = False
        self.refused_saves = 0

    def check(self) -> None:
        """Fail like a database that does not answer.

        Raises:
            ConnectionError: If it is down.
        """
        if self.is_down:
            raise ConnectionError


class Sessions:
    """Keep the guests. See `interfaces.SessionRepository`."""

    def __init__(self, tables: Tables) -> None:
        """Keep the data in the tables.

        Args:
            tables: What the database holds.
        """
        self._tables = tables

    async def create_guest(
        self, cookie_hash: bytes, language: names.Language
    ) -> sessions.Guest:
        """Create a guest.

        Args:
            cookie_hash: Hash of the secret of the browser.
            language: Language of the person.

        Returns:
            The guest.
        """
        guest = sessions.Guest(uuid.uuid4(), language, cookie_hash)
        self._tables.guests[cookie_hash] = guest
        return guest

    async def find_guest(self, cookie_hash: bytes) -> sessions.Guest | None:
        """Find a guest.

        Args:
            cookie_hash: Hash of the secret of the browser.

        Returns:
            The guest, if there is one.
        """
        self._tables.check()
        return self._tables.guests.get(cookie_hash)

    async def save_language(
        self, guest_id: uuid.UUID, language: names.Language
    ) -> None:
        """Change the language of a guest.

        Args:
            guest_id: Guest.
            language: Language of the person.
        """
        for key, guest in self._tables.guests.items():
            if guest.id == guest_id:
                self._tables.guests[key] = dataclasses.replace(
                    guest, language=language
                )

    async def add_seat(self, seat: sessions.Seat) -> None:
        """Give a seat to a guest.

        Args:
            seat: Seat to keep.
        """
        self._tables.seats.append(seat)

    async def find_seat(self, guest_id: uuid.UUID) -> sessions.Seat | None:
        """Find the seat of a guest.

        Args:
            guest_id: Guest.

        Returns:
            The seat, if there is one.
        """
        return next(
            (s for s in self._tables.seats if s.guest_id == guest_id), None
        )

    async def list_seats(self, room_id: uuid.UUID) -> tuple[sessions.Seat, ...]:
        """List the seats of a room.

        Args:
            room_id: Room.

        Returns:
            The seats, in the order of arrival.
        """
        self._tables.check()
        return tuple(s for s in self._tables.seats if s.room_id == room_id)

    async def remove_seat(self, seat_id: uuid.UUID) -> None:
        """Remove a seat, and the room when it was the last one.

        Args:
            seat_id: Seat.
        """
        gone = next(s for s in self._tables.seats if s.id == seat_id)
        self._tables.seats.remove(gone)
        self._tables.interviews.pop(seat_id, None)
        left = await self.list_seats(gone.room_id)
        if not left:
            del self._tables.rows[gone.room_id]
        elif gone.is_host:
            position = self._tables.seats.index(left[0])
            self._tables.seats[position] = dataclasses.replace(
                left[0], is_host=True
            )

    async def save_interview(
        self, seat_id: uuid.UUID, interview: sessions.Interview
    ) -> None:
        """Save the answers of a person.

        Args:
            seat_id: Seat.
            interview: Answers of the person.
        """
        self._tables.interviews[seat_id] = interview

    async def read_interview(
        self, seat_id: uuid.UUID
    ) -> sessions.Interview | None:
        """Read the answers of a person.

        Args:
            seat_id: Seat.

        Returns:
            The answers, if there are any.
        """
        return self._tables.interviews.get(seat_id)

    async def list_interviewed(
        self, room_id: uuid.UUID
    ) -> frozenset[uuid.UUID]:
        """List the seats with an interview.

        Args:
            room_id: Room.

        Returns:
            Their identifiers.
        """
        del room_id
        return frozenset(self._tables.interviews)


class Rooms:
    """Keep the rooms. See `interfaces.RoomRepository`."""

    def __init__(self, tables: Tables, life: datetime.timedelta) -> None:
        """Keep the data in the tables.

        Args:
            tables: What the database holds.
            life: Time that a room stays open if nobody does anything.
        """
        self._tables = tables
        self._life = life

    def _compute_expiry(self, left: datetime.timedelta) -> int:
        """Compute when a room expires.

        Args:
            left: Time that it stays open.

        Returns:
            The time, in milliseconds since 1970.
        """
        return live_room.read_clock() + int(left.total_seconds() * 1000)

    async def create(self, room: sessions.Room) -> None:
        """Create a room.

        Args:
            room: Room to keep.
        """
        self._tables.rows[room.id] = _Row(
            room, expires_at_ms=self._compute_expiry(self._life)
        )

    async def find(self, room_id: uuid.UUID) -> sessions.Room | None:
        """Find a room.

        Args:
            room_id: Room.

        Returns:
            The room, if it exists.
        """
        self._tables.check()
        row = self._tables.rows.get(room_id)
        return row.room if row else None

    async def find_by_code(self, code: str) -> sessions.Room | None:
        """Find a room by its code.

        Args:
            code: Code of the room.

        Returns:
            The room, if it exists.
        """
        return next(
            (r.room for r in self._tables.rows.values() if r.room.code == code),
            None,
        )

    async def find_by_invite(self, invite_hash: bytes) -> sessions.Room | None:
        """Find a room by its link.

        Args:
            invite_hash: Hash of the link.

        Returns:
            The room, if it exists.
        """
        return next(
            (
                r.room
                for r in self._tables.rows.values()
                if r.room.invite_hash == invite_hash
            ),
            None,
        )

    async def save_options(
        self, room_id: uuid.UUID, lives: int, ais: int
    ) -> None:
        """Change the options of a room.

        Args:
            room_id: Room.
            lives: Lives of each player.
            ais: AIs of the match.
        """
        row = self._tables.rows[room_id]
        row.room = dataclasses.replace(row.room, lives=lives, ais=ais)

    async def claim(
        self,
        room_id: uuid.UUID,
        owner: uuid.UUID,
        duration: datetime.timedelta,
    ) -> sessions.ClaimedRoom | None:
        """Take a room that nobody attends.

        Args:
            room_id: Room.
            owner: Server that asks.
            duration: How long the lease lasts.

        Returns:
            The room, or nothing when another server has it.
        """
        self._tables.check()
        row = self._tables.rows.get(room_id)
        now_ms = live_room.read_clock()
        if row is None or (row.owner and row.lease_until_ms > now_ms):
            return None
        row.owner = owner
        row.epoch += 1
        row.lease_until_ms = now_ms + int(duration.total_seconds() * 1000)
        return sessions.ClaimedRoom(
            sessions.Lease(room_id, owner, row.epoch),
            json.loads(row.state) if row.state else None,
        )

    def _find_owned(self, lease: sessions.Lease) -> _Row | None:
        """Find a room if the lease is still valid.

        Args:
            lease: Lease of the room.

        Returns:
            The row, if the lease is valid.
        """
        self._tables.check()
        row = self._tables.rows.get(lease.room_id)
        is_owned = row and (row.owner, row.epoch) == (lease.owner, lease.epoch)
        return row if is_owned else None

    async def renew(
        self, lease: sessions.Lease, duration: datetime.timedelta
    ) -> bool:
        """Extend a lease.

        Args:
            lease: Lease of the room.
            duration: How long the lease lasts.

        Returns:
            Whether the lease was valid.
        """
        row = self._find_owned(lease)
        if row:
            row.lease_until_ms = live_room.read_clock() + int(
                duration.total_seconds() * 1000
            )
        return row is not None

    async def save_state(
        self,
        lease: sessions.Lease,
        state: dict[str, Any],
        life_left: datetime.timedelta,
    ) -> bool:
        """Save the match.

        Args:
            lease: Lease of the room.
            state: State of the match.
            life_left: Time that the room stays open.

        Returns:
            Whether the lease was valid.
        """
        self._tables.refused_saves += self._tables.is_down
        row = self._find_owned(lease)
        if row:
            row.state = json.dumps(state)
            row.expires_at_ms = self._compute_expiry(life_left)
            row.room = dataclasses.replace(
                row.room, status="playing", code=None
            )
        return row is not None

    async def open_again(self, lease: sessions.Lease, code: str) -> bool:
        """Return a room to the waiting state.

        Args:
            lease: Lease of the room.
            code: Code of the room.

        Returns:
            Whether the lease was valid.
        """
        row = self._find_owned(lease)
        if row:
            row.state = row.owner = None
            row.expires_at_ms = self._compute_expiry(self._life)
            row.room = dataclasses.replace(
                row.room, status="waiting", code=code
            )
        return row is not None

    async def release(self, lease: sessions.Lease) -> None:
        """Let another server take the room.

        Args:
            lease: Lease of the room.
        """
        row = self._find_owned(lease)
        if row:
            row.owner = None

    async def find_life_left(
        self, room_id: uuid.UUID
    ) -> datetime.timedelta | None:
        """Find how long a room stays open.

        Args:
            room_id: Room.

        Returns:
            The time, or nothing when it has passed.
        """
        self._tables.check()
        row = self._tables.rows.get(room_id)
        left_ms = row.expires_at_ms - live_room.read_clock() if row else 0
        if left_ms <= 0:
            return None
        return datetime.timedelta(milliseconds=left_ms)

    async def extend_life(self, room_id: uuid.UUID) -> None:
        """Count the quiet time of a room again.

        Args:
            room_id: Room.
        """
        row = self._tables.rows.get(room_id)
        if row:
            row.expires_at_ms = self._compute_expiry(self._life)

    async def delete(self, room_id: uuid.UUID) -> None:
        """Delete a room.

        Args:
            room_id: Room.
        """
        self._tables.rows.pop(room_id, None)

    async def delete_expired(self) -> int:
        """Delete nothing, because no test needs it.

        Returns:
            How many rooms it deleted.
        """
        return 0


class Ledger:
    """Give every call, or refuse the reservations."""

    def __init__(self) -> None:
        """Start without reservations."""
        self.is_empty = False
        self.reserved: set[uuid.UUID] = set()

    async def spend(self, *_: object) -> quota_schemas.Permit:
        """Allow a call.

        Args:
            *_: Ignored.

        Returns:
            The permission.
        """
        return quota_schemas.Permit(True)

    async def record(self, *_: object) -> None:
        """Ignore the result of a call.

        Args:
            *_: Ignored.
        """
        return None

    async def reserve(
        self, room_id: uuid.UUID, **_: object
    ) -> quota_schemas.Reservation:
        """Reserve calls, unless there are none left.

        Args:
            room_id: Room.
            **_: Ignored.

        Returns:
            Whether it could.
        """
        if not self.is_empty:
            self.reserved.add(room_id)
        return quota_schemas.Reservation(not self.is_empty, 0, 0, None)

    async def release(self, room_id: uuid.UUID) -> None:
        """Return the calls of a room.

        Args:
            room_id: Room.
        """
        self.reserved.discard(room_id)

    async def count_calls_left(self) -> int | None:
        """Tell that there is no limit.

        Returns:
            Nothing.
        """
        return None


class Gate:
    """Answer every call of the AI with the same turn."""

    def __init__(self) -> None:
        """Start without calls."""
        self.calls: list[llm.LlmCall] = []

    async def ask(self, call: llm.LlmCall) -> llm.LlmResult:
        """Answer a call.

        Args:
            call: What the AI asks.

        Returns:
            The same turn, with another number.
        """
        self.calls.append(call)
        text = json.dumps({
            "speak": True,
            "text": f"hola {len(self.calls)}",
            "impostor_vote": None,
            "ai_vote": None,
        })
        return llm.LlmResult("answered", llm.ChatReply(text, "test", 1, 1))


class Process:
    """Run the live rooms of a server."""

    def __init__(
        self,
        tables: Tables,
        quiet_life: datetime.timedelta = datetime.timedelta(minutes=15),
    ) -> None:
        """Start a server.

        Args:
            tables: What the database holds.
            quiet_life: Time that a room stays open if nobody does anything.
        """
        self.gate = Gate()
        self.ledger = Ledger()
        self.sessions = Sessions(tables)
        self.rooms = Rooms(tables, quiet_life)
        self.lobby = lobbies.Lobby(self.sessions, self.rooms, 1)
        limits = settings.LlmSettings("x", "x", "x", 18, 50, 40, "x")
        self.hub = hubs.Hub(
            live_room.Shared(
                sessions=self.sessions,
                rooms=self.rooms,
                lobby=self.lobby,
                keeper=quota.QuotaKeeper(self.ledger, self.ledger, limits),
                ai_settings=games.AiSettings(self.gate, limits.max_per_ai),
                quiet_life=quiet_life,
            )
        )


class Phone:
    """Play as a browser: keep everything that arrives."""

    def __init__(self, cookie: str) -> None:
        """Start without a connection.

        Args:
            cookie: Secret of the browser.
        """
        self.cookie = cookie
        self.events: list[events.ServerEvent] = []
        self.code: int | None = None
        self.connection: connections.Connection | None = None
        self._process: Process | None = None
        self._reading: asyncio.Task[None] | None = None
        self._actions = 0

    async def connect(self, process: Process) -> None:
        """Connect to a server.

        Args:
            process: Server.
        """
        self._process = process
        self.code = None
        self.events = []
        self.connection = await process.hub.connect(self.cookie)
        assert self.connection
        self._reading = asyncio.create_task(self._read(self.connection))

    async def _read(self, connection: connections.Connection) -> None:
        """Read until the server closes.

        Args:
            connection: Connection.
        """
        try:
            while True:
                text = await connection.take()
                self.events.append(_EVENTS.validate_json(text))
        except connections.ClosedError as error:
            self.code = error.code

    async def drop(self) -> None:
        """Lose the connection."""
        assert self._process and self.connection
        await self._process.hub.disconnect(self.connection)

    async def send(self, kind: str, **fields: object) -> str:
        """Send an action.

        Args:
            kind: Type of the action.
            **fields: Content of the action.

        Returns:
            The identifier of the action.
        """
        assert self._process and self.connection
        self._actions += 1
        action_id = f"{self.cookie[:6]}-{self._actions}"
        await self._process.hub.receive(
            self.connection,
            json.dumps({"v": 1, "id": action_id, "type": kind, **fields}),
        )
        return action_id

    def list_all[T: events.ServerEvent](self, kind: type[T]) -> list[T]:
        """List the messages of a type.

        Args:
            kind: Type to look for.

        Returns:
            The messages, in order.
        """
        return [event for event in self.events if isinstance(event, kind)]

    def get_view(self) -> views.PlayerView:
        """Get the last whole view.

        Returns:
            The view.
        """
        return self.list_all(events.ViewReplaced)[-1].view

    def get_phase(self) -> tuple[int, names.Phase]:
        """Get the last phase that was announced.

        Returns:
            The round and the phase.
        """
        found = [(self.get_view().round, self.get_view().phase)]
        found += [
            (e.round, e.phase) for e in self.list_all(events.PhaseStarted)
        ]
        return max(found, key=lambda item: (item[0], _PHASES.index(item[1])))


_PHASES: list[names.Phase] = [
    "map",
    "topic",
    "meeting",
    "vote",
    "result",
    "reveal",
]


async def wait_until(is_done: Callable[[], bool]) -> None:
    """Wait until something is true, or fail.

    Args:
        is_done: Tells whether it is.
    """
    async with asyncio.timeout(_WAIT_S):
        while not is_done():
            await asyncio.sleep(0.01)


async def fill_room(process: Process, players: int, ais: int) -> list[Phone]:
    """Create a room with players who are ready.

    Args:
        process: Server.
        players: How many.
        ais: AIs of the match.

    Returns:
        The players. The first one is the host.
    """
    phones: list[Phone] = []
    code = ""
    lives = rules.get_match_rules(players, ais).default_lives
    for i in range(players):
        if i == 0:
            entry = await process.lobby.create_room(
                http.CreateRoomRequest(
                    name="P0",
                    language="es",
                    mode="group",
                    options=views.RoomOptions(lives=lives, ais=ais),
                ),
                None,
                "x",
            )
            code = entry.response.lobby.code
        else:
            entry = await process.lobby.join_room(
                http.JoinRoomRequest(name=f"P{i}", language="es", key=code),
                None,
                "x",
            )
        phones.append(Phone(entry.cookie))
        await process.lobby.save_interview(
            entry.cookie,
            http.InterviewRequest(
                answers=("si", "no", f"secreto {i}", "nada"),
                accepts_notice=True,
            ),
        )
    return phones


async def start_match(process: Process, players: int, ais: int) -> list[Phone]:
    """Start a match with everybody connected.

    Args:
        process: Server.
        players: How many.
        ais: AIs of the match.

    Returns:
        The players. The first one is the host.
    """
    phones = await fill_room(process, players, ais)
    for phone in phones:
        await phone.connect(process)
    await process.hub.start(phones[0].cookie)
    await wait_until(
        lambda: all(phone.list_all(events.ViewReplaced) for phone in phones)
    )
    return phones
