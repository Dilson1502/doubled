"""Run a room: one queue, one clock and the connections of its players.

Everything that happens in a room waits in its queue, so that two things never
happen at once and nothing needs a lock.
"""

import asyncio
from collections.abc import Awaitable
from collections.abc import Callable
import dataclasses
import datetime
import logging
import math
import secrets
import time
from typing import Any
from typing import Final
import uuid

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import names
from src.io.schemas import sessions
from src.services import interfaces
from src.services.ai import quota
from src.services.lobby import lobby as lobbies
from src.services.lobby import problems
from src.services.lobby import tokens
from src.services.rooms import connection as connections
from src.services.rooms import game as games
from src.services.rooms import intake as intakes
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import topics

_MS: Final = 1000
_SEED_BYTES: Final = 32
_CODE_TRIES: Final = 10
_DEAL_TRIES: Final = 3
# Say this while the room waits, when there is no process that owns it.
_NO_GEN: Final = 0

# Let another process take the room when this one stops renewing it.
_LEASE: Final = datetime.timedelta(seconds=10)
# Lose this much, at most, when the process dies without a warning.
_SAVE_MS: Final = 2 * _MS
_RETRY_MS: Final = 1 * _MS
# Continue the match from the same point after a wait longer than this one.
_NOTICEABLE_MS: Final = 1 * _MS
# Stop waiting for the database after this time, and leave the last copy.
_MAX_WAIT_MS: Final = 5 * 60 * _MS
_PAUSE_AFTER_ERROR_S: Final = 1.0

_logger = logging.getLogger(__name__)


def read_clock() -> int:
    """Read the clock.

    Returns:
        Milliseconds since 1970.
    """
    return time.time_ns() // 1_000_000


@dataclasses.dataclass(frozen=True)
class Shared:
    """Hold what every room of this process shares.

    Attributes:
        sessions: Seats and interviews.
        rooms: Rooms, with the copy of their matches.
        lobby: What the players see while a room waits.
        keeper: Reservations of the calls to the model.
        ai_settings: What the AIs need.
        quiet_life: Time that a room stays open if nobody does anything.
        owner: Identifier of this process.
        read_clock: Returns the current time, in milliseconds since 1970.
    """

    sessions: interfaces.SessionRepository
    rooms: interfaces.RoomRepository
    lobby: lobbies.Lobby
    keeper: quota.QuotaKeeper
    ai_settings: games.AiSettings
    quiet_life: datetime.timedelta
    owner: uuid.UUID = dataclasses.field(default_factory=uuid.uuid4)
    read_clock: Callable[[], int] = read_clock


@dataclasses.dataclass(frozen=True, eq=False)
class _Request:
    """Hold something that waits for its turn in the queue.

    Attributes:
        work: What to do.
        done: Tells who asked for it that everybody knows it, or why not.
    """

    work: Callable[[], Awaitable[None]]
    done: asyncio.Future[None]

    def fail(self, error: Exception) -> None:
        """Give an error to who asked, if they still wait.

        Args:
            error: Why it was not done.
        """
        if not self.done.done():
            self.done.set_exception(error)


class LiveRoom:
    """Attend a room while somebody is connected or its match goes on."""

    def __init__(
        self,
        room_id: uuid.UUID,
        shared: Shared,
        forget: Callable[[uuid.UUID], None],
    ) -> None:
        """Create the room and start to attend its queue.

        Args:
            room_id: Room.
            shared: What every room shares.
            forget: Tells that this object does not attend the room anymore.
        """
        self._id = room_id
        self._shared = shared
        self._forget = forget
        self._queue: asyncio.Queue[_Request] = asyncio.Queue()
        self._connections: dict[uuid.UUID, connections.Connection] = {}
        self._intakes: dict[uuid.UUID, intakes.Intake] = {}
        self._game: games.Game | None = None
        self._lease: sessions.Lease | None = None
        self._claim_at_ms: int | None = None
        self._save_at_ms = 0
        # Know it once the room or its match is read.
        self._closes_at_ms: int | None = None
        self._copying: asyncio.Task[None] | None = None
        self._has_lost_room = False
        self._has_released_quota = False
        self._is_over = False
        # Forget it with the process: repeating a topic harms nobody.
        self._used_topics: frozenset[str] = frozenset()
        self._task = asyncio.create_task(self._run())

    # Answer the rest of the server.

    async def connect(self, connection: connections.Connection) -> None:
        """Attend a browser, and send it everything that it can see.

        Args:
            connection: The browser. It takes the place of any other one of
                the same player.
        """
        await self._do(lambda: self._connect(connection))

    async def disconnect(self, connection: connections.Connection) -> None:
        """Forget a browser that is not there anymore. Nobody is told.

        Args:
            connection: The browser.
        """
        await self._do(lambda: self._disconnect(connection))

    async def refresh(self) -> None:
        """Show the waiting room again, because something changed."""
        await self._do(self._show_lobby)

    async def start(self, seat: sessions.Seat) -> None:
        """Start the match.

        Args:
            seat: Seat of who asks.

        Raises:
            LobbyError: If it cannot start.
        """
        await self._do(lambda: self._start(seat))

    async def prepare_rematch(self, seat: sessions.Seat) -> None:
        """Go back to the waiting room after a match.

        Args:
            seat: Seat of who asks.

        Raises:
            LobbyError: If the match has not ended or it is not their decision.
        """
        await self._do(lambda: self._prepare_rematch(seat))

    async def leave(self, seat: sessions.Seat) -> None:
        """Take out a player, with their seat.

        Args:
            seat: Their seat.
        """
        await self._do(lambda: self._leave(seat))

    async def close(self) -> None:
        """Save the match and let another process take the room."""
        await self._do(self._release_room)

    def cancel(self) -> None:
        """Stop without saving, when closing takes too long."""
        self._task.cancel()
        self._end(connections.RESTART)
        self._refuse_waiting()

    async def receive(
        self, connection: connections.Connection, action: actions.ClientAction
    ) -> None:
        """Receive an action of a browser.

        Args:
            connection: The browser.
            action: What its player asks for.
        """
        intake = self._intakes.setdefault(connection.seat.id, intakes.Intake())
        now_ms = self._shared.read_clock()
        if intake.is_repeated(action):
            return
        if not intake.has_room(now_ms) or not intake.accept(action, now_ms):
            connection.reject(action.id, "too_fast", self._get_gen())
            return
        await self._do(lambda: self._act(connection, action))

    def reject_message(self, connection: connections.Connection) -> None:
        """Answer a message that cannot be understood.

        Args:
            connection: The browser.
        """
        intake = self._intakes.setdefault(connection.seat.id, intakes.Intake())
        is_slow = intake.has_room(self._shared.read_clock())
        connection.reject(
            None, "invalid_message" if is_slow else "too_fast", self._get_gen()
        )

    # Attend the queue and the clock.

    async def _do(self, work: Callable[[], Awaitable[None]]) -> None:
        """Do something in its turn, and wait until everybody knows it.

        Args:
            work: What to do. Its errors go to who asked for it.

        Raises:
            LobbyError: If this object does not attend the room anymore.
        """
        if self._is_over:
            raise problems.LobbyError("unavailable")
        request = _Request(work, asyncio.get_running_loop().create_future())
        self._queue.put_nowait(request)
        await request.done

    async def _attend(self, request: _Request) -> None:
        """Do what somebody asked for.

        Args:
            request: What to do.
        """
        try:
            await request.work()
            await self._tell()
        except Exception as error:
            request.fail(error)
        if not request.done.done():
            request.done.set_result(None)

    async def _run(self) -> None:
        """Attend the queue and the clock until there is nothing to do."""
        while not self._is_over:
            try:
                await self._attend_once()
            except Exception as error:  # Never leave a room without its clock.
                # Write only the kind of error: its text may have a name.
                _logger.error("A room failed: %s", type(error).__name__)
                await asyncio.sleep(_PAUSE_AFTER_ERROR_S)
        self._refuse_waiting()

    async def _attend_once(self) -> None:
        """Do the next thing of the queue, or what is due by the clock."""
        request = None
        due_ms = self._find_due_time()
        limit_s = None
        if due_ms is not None:
            limit_s = max(0, due_ms - self._shared.read_clock()) / _MS
        try:
            async with asyncio.timeout(limit_s):
                request = await self._queue.get()
        except TimeoutError:
            pass
        if request:
            await self._attend(request)
        await self._keep_up()

    def _refuse_waiting(self) -> None:
        """Let go of who still waits in the queue of a closed room."""
        while not self._queue.empty():
            self._queue.get_nowait().fail(problems.LobbyError("unavailable"))

    def _find_due_time(self) -> int | None:
        """Find when something has to be done without anybody asking.

        Returns:
            The time, or nothing when the room only waits.
        """
        times = [self._claim_at_ms]
        if self._closes_at_ms is not None:
            notice_ms = self._closes_at_ms - rules.CLOSING_NOTICE_S * _MS
            has_warned = notice_ms <= self._shared.read_clock()
            times.append(self._closes_at_ms if has_warned else notice_ms)
        if self._game:
            times += [self._save_at_ms, self._game.find_next_change()]
        return min((time for time in times if time is not None), default=None)

    async def _keep_up(self) -> None:
        """Do everything that is due now."""
        now_ms = self._shared.read_clock()
        if self._claim_at_ms is not None and self._claim_at_ms <= now_ms:
            await self._resume()
        if self._game is not None:
            self._game.advance()
            await self._tell()
        if self._game is not None:
            self._keep_copy(now_ms)
        if self._game is not None:
            await self._check_end()
        await self._watch_quiet()
        is_idle = (
            self._game is None
            and self._claim_at_ms is None
            and not self._connections
            and self._queue.empty()
        )
        if is_idle and not self._is_over:
            self._end(connections.RESTART)

    def _end(self, code: int) -> None:
        """Stop attending the room.

        Args:
            code: Closing code for whoever is still connected.
        """
        self._is_over = True
        if self._game:
            self._game.stop()
        self._game = None
        self._lease = None
        self._claim_at_ms = None
        self._closes_at_ms = None
        for connection in self._connections.values():
            connection.close(code)
        self._connections = {}
        self._forget(self._id)

    def _get_gen(self) -> int:
        """Return the number of the process that has the room.

        Returns:
            The number, which is fixed while the room waits.
        """
        return self._game.gen if self._game else _NO_GEN

    # Close the room when nobody does anything.

    def _get_life_left(self) -> datetime.timedelta:
        """Return how long the room stays open if nobody does anything.

        Returns:
            The time, never below zero.
        """
        if self._closes_at_ms is None:
            return self._shared.quiet_life
        left_ms = self._closes_at_ms - self._shared.read_clock()
        return datetime.timedelta(milliseconds=max(0, left_ms))

    async def _read_life_left(self) -> bool:
        """Read how long the room stays open.

        Returns:
            Whether it still does.
        """
        left = await self._shared.rooms.find_life_left(self._id)
        now_ms = self._shared.read_clock()
        self._closes_at_ms = now_ms + (
            math.ceil(left.total_seconds() * _MS) if left else 0
        )
        return left is not None

    async def _extend_life(self) -> None:
        """Count the quiet time again, because somebody did something.

        The copy of a match takes the new time to Postgres.
        """
        if self._game is None:
            await self._shared.rooms.extend_life(self._id)
        life_ms = int(self._shared.quiet_life.total_seconds() * _MS)
        self._closes_at_ms = self._shared.read_clock() + life_ms

    async def _watch_quiet(self) -> None:
        """Close the room if it is quiet, or tell everybody that it will."""
        if self._closes_at_ms is None:
            return
        left_ms = self._closes_at_ms - self._shared.read_clock()
        if left_ms <= 0 and await self._close_quiet():
            return
        is_closing = 0 < left_ms <= rules.CLOSING_NOTICE_S * _MS
        for connection in self._connections.values():
            # Wait for its first message, which is always whole.
            if connection.next_n == 1 or connection.knows_closing == is_closing:
                continue
            connection.knows_closing = is_closing
            connection.send([
                events.ClosingChanged(
                    gen=self._get_gen(),
                    n=connection.next_n,
                    left_ms=left_ms if is_closing else None,
                )
            ])

    async def _close_quiet(self) -> bool:
        """Delete the room, unless somebody has just changed it.

        Returns:
            Whether it was deleted.
        """
        # Ask Postgres while it waits, because the requests over HTTP write
        # there first.
        if self._game is None and await self._read_life_left():
            return False
        if self._game and not self._has_released_quota:
            await self._shared.keeper.release(self._id)
        await self._shared.rooms.delete(self._id)
        self._end(connections.CLOSED_QUIET)
        return True

    # Keep the copy in Postgres.

    async def _tell(self) -> None:
        """Tell everybody what is new, once it cannot be lost."""
        if self._game is None:
            return
        if self._game.has_new_facts() and not await self._save_surely():
            return
        self._game.publish(tuple(self._connections.values()))

    async def _save(self) -> bool:
        """Save the match.

        Returns:
            Whether the room still belongs to this process. When it does not,
            this process lets it go.
        """
        assert self._game and self._lease
        is_saved = await self._shared.rooms.save_state(
            self._lease, self._game.write(), self._get_life_left()
        )
        self._save_at_ms = self._shared.read_clock() + _SAVE_MS
        if not is_saved:
            _logger.warning("Another process has taken a room")
            self._end(connections.RESTART)
        return is_saved

    async def _save_surely(self) -> bool:
        """Save the match, and hold it still while Postgres does not answer.

        Returns:
            Whether the match goes on here.
        """
        assert self._game
        started_ms = self._shared.read_clock()
        has_failed = False
        await self._finish_copy()
        while True:
            try:
                if not await self._save():
                    return False
                break
            except Exception as error:
                _logger.error("A save failed: %s", type(error).__name__)
                has_failed = True
            if self._shared.read_clock() - started_ms > _MAX_WAIT_MS:
                self._end(connections.TRY_LATER)
                return False
            await asyncio.sleep(_RETRY_MS / _MS)
        waited_ms = self._shared.read_clock() - started_ms
        # Do not measure a retry: it lasts as long as the limit, more or less.
        if has_failed or waited_ms > _NOTICEABLE_MS:
            self._add_pause(waited_ms)
        return True

    def _add_pause(self, pause_ms: int) -> None:
        """Continue the match where it was, and show it whole again.

        Args:
            pause_ms: Time that nobody could play.
        """
        assert self._game
        self._game.add_pause(pause_ms)
        if self._closes_at_ms is not None:
            self._closes_at_ms += pause_ms
        for connection in self._connections.values():
            connection.needs_all = True

    def _keep_copy(self, now_ms: int) -> None:
        """Renew the permission and the copy now and then.

        It does not wait for Postgres, so that the match goes on without it
        until something cannot be undone.

        Args:
            now_ms: Current time.
        """
        assert self._game and self._lease
        if self._has_lost_room:
            _logger.warning("Another process has taken a room")
            self._end(connections.RESTART)
            return
        if now_ms < self._save_at_ms:
            return
        self._save_at_ms = now_ms + _SAVE_MS
        if self._copying is None or self._copying.done():
            self._copying = asyncio.create_task(
                self._copy(
                    self._lease, self._game.write(), self._get_life_left()
                )
            )

    async def _copy(
        self,
        lease: sessions.Lease,
        state: dict[str, Any],
        life_left: datetime.timedelta,
    ) -> None:
        """Renew the permission and save a copy, or try later.

        Args:
            lease: Current permission.
            state: The match.
            life_left: Time that the room stays open.
        """
        try:
            is_ours = await self._shared.rooms.renew(lease, _LEASE)
            if is_ours:
                is_ours = await self._shared.rooms.save_state(
                    lease, state, life_left
                )
        except Exception as error:
            _logger.warning("A copy failed: %s", type(error).__name__)
            return
        if not is_ours and lease == self._lease:
            self._has_lost_room = True

    async def _finish_copy(self) -> None:
        """Wait for the copy on its way, so that it does not land too late."""
        if self._copying:
            await self._copying
        self._copying = None

    async def _check_end(self) -> None:
        """Let go of what a finished match does not need."""
        assert self._game
        has_ended = self._game.match.phase == "reveal"
        if has_ended and not self._has_released_quota:
            await self._shared.keeper.release(self._id)
            self._has_released_quota = True

    async def _resume(self) -> None:
        """Take a match that another process left, when it is free."""
        self._claim_at_ms = self._shared.read_clock() + _RETRY_MS
        claimed = await self._shared.rooms.claim(
            self._id, self._shared.owner, _LEASE
        )
        if claimed is None:
            # Wait for the other process, unless the room does not exist.
            if await self._shared.rooms.find(self._id) is None:
                self._end(connections.NO_SEAT)
            return
        self._claim_at_ms = None
        if claimed.state is None:
            await self._shared.rooms.release(claimed.lease)
            await self._show_lobby()
            return
        try:
            saved = games.read_saved(claimed.state)
        except ValueError:
            _logger.error("A saved match cannot be read")
            await self._shared.rooms.delete(self._id)
            self._end(connections.NO_SEAT)
            return
        await self._read_life_left()
        await self._take_match(saved, claimed.lease)
        assert self._game
        # Continue where it was: nobody could play without a server.
        now_ms = self._shared.read_clock()
        self._add_pause(max(0, now_ms - saved.match.now_ms))
        for character in saved.match.characters:
            seat_id = uuid.UUID(character.seat)
            if seat_id not in self._connections:
                self._game.record_presence(character.seat, now_ms)
            else:
                self._game.record_presence(character.seat, None)
        await self._tell()

    async def _take_match(
        self, saved: games.Saved, lease: sessions.Lease
    ) -> None:
        """Start to run a match in this process.

        Args:
            saved: The match.
            lease: Permission to write.
        """
        interviews: dict[str, sessions.Interview] = {}
        if saved.match.ais_to_enter:
            for character in saved.match.characters:
                found = await self._shared.sessions.read_interview(
                    uuid.UUID(character.seat)
                )
                if found:
                    interviews[character.seat] = found
        self._lease = lease
        self._game = games.Game(
            saved,
            lease,
            interviews,
            self._shared.ai_settings,
            self._submit_for_ai,
            self._shared.read_clock,
        )
        self._has_released_quota = False
        self._has_lost_room = False
        for connection in self._connections.values():
            connection.needs_all = True
            self._game.record_language(
                str(connection.seat.id), connection.language
            )

    # Do what comes in its turn.

    async def _connect(self, connection: connections.Connection) -> None:
        """Attend a browser.

        Args:
            connection: The browser.
        """
        seat = connection.seat
        previous = self._connections.pop(seat.id, None)
        if previous:
            previous.close(connections.OPENED_ELSEWHERE)
        self._connections[seat.id] = connection
        if self._game:
            self._game.record_language(str(seat.id), connection.language)
            self._game.record_presence(str(seat.id), None)
        elif self._claim_at_ms is None:
            try:
                await self._show_lobby()
            except Exception:
                del self._connections[seat.id]
                raise

    async def _disconnect(self, connection: connections.Connection) -> None:
        """Forget a browser.

        Args:
            connection: The browser.
        """
        seat_id = connection.seat.id
        if self._connections.get(seat_id) is not connection:
            return
        del self._connections[seat_id]
        if self._game:
            self._game.record_presence(str(seat_id), connection.last_seen_ms)

    async def _show_lobby(self) -> None:
        """Send the waiting room to everybody, or find the match instead."""
        if self._game or not self._connections:
            return
        room = await self._shared.rooms.find(self._id)
        if room and room.status == "playing":
            self._claim_at_ms = self._shared.read_clock()
            return
        if room:
            await self._read_life_left()
        shown = await self._shared.lobby.build_views(self._id)
        for seat_id, connection in tuple(self._connections.items()):
            view = shown.get(seat_id)
            if view is None:
                connection.close(connections.NO_SEAT)
                del self._connections[seat_id]
                continue
            connection.send([
                events.LobbyChanged(
                    gen=_NO_GEN, n=connection.next_n, lobby=view
                )
            ])

    async def _act(
        self, connection: connections.Connection, action: actions.ClientAction
    ) -> None:
        """Do what a player asks for.

        Args:
            connection: Their browser.
            action: What they ask for.
        """
        if self._connections.get(connection.seat.id) is not connection:
            return
        if self._game or isinstance(action, actions.Stay):
            await self._extend_life()
        if isinstance(action, actions.Stay):
            return
        rejection: names.RejectionCode | None = "wrong_phase"
        if self._game:
            participant = self._game.find_participant(str(connection.seat.id))
            if participant:
                rejection = self._game.act(participant, action)
        if rejection:
            connection.reject(action.id, rejection, self._get_gen())

    async def _submit_for_ai(
        self, character: str, action: actions.ClientAction
    ) -> names.RejectionCode | None:
        """Put an action of an AI in the same queue as the others.

        Args:
            character: Character that it controls.
            action: What it asks for.

        Returns:
            Why it did nothing, if so.
        """
        rejection: names.RejectionCode | None = None

        async def act() -> None:
            """Do the action, if the match goes on."""
            nonlocal rejection
            if self._game:
                # Count it like the one of a person: if it did not, the notice
                # that the room closes would tell who is an AI.
                await self._extend_life()
                participant = match_state.Participant(character, is_ai=True)
                rejection = self._game.act(participant, action)

        await self._do(act)
        return rejection

    async def _leave(self, seat: sessions.Seat) -> None:
        """Take out a player.

        Args:
            seat: Their seat.
        """
        await self._shared.sessions.remove_seat(seat.id)
        connection = self._connections.pop(seat.id, None)
        if connection:
            connection.close(connections.NO_SEAT)
        if self._game is None:
            await self._show_lobby()
            return
        if await self._shared.rooms.find(self._id) is None:
            # Close the room that the last player has taken with them.
            self._end(connections.NO_SEAT)
            return
        self._game.remove_person(str(seat.id))

    async def _release_room(self) -> None:
        """Save the match, let the room go and ask everybody to come back."""
        lease = self._lease
        if self._game and lease:
            self._game.advance()
            await self._finish_copy()
            if await self._save():
                await self._shared.rooms.release(lease)
        if not self._is_over:
            self._end(connections.RESTART)

    # Start a match, and prepare the next one.

    async def _start(self, seat: sessions.Seat) -> None:
        """Deal the match, once everything is ready.

        Args:
            seat: Seat of who asks.

        Raises:
            LobbyError: If it cannot start.
        """
        room = await self._shared.rooms.find(self._id)
        if room is None:
            raise problems.LobbyError("room_not_found")
        if self._game or room.status != "waiting":
            raise problems.LobbyError("match_started")
        await self._extend_life()
        await self._list_ready_seats(room, seat)
        problem = await self._shared.keeper.reserve(self._id, room.ais)
        if problem:
            raise problems.LobbyError("ai_quota", problem)
        claimed = await self._shared.rooms.claim(
            self._id, self._shared.owner, _LEASE
        )
        if claimed is None:
            await self._shared.keeper.release(self._id)
            raise problems.LobbyError("unavailable")
        try:
            saved = await self._deal(room, seat, claimed.lease)
            await self._take_match(saved, claimed.lease)
        except BaseException:
            await self._undo_start(claimed.lease)
            raise
        assert self._game
        now_ms = self._shared.read_clock()
        for character in saved.match.characters:
            if uuid.UUID(character.seat) not in self._connections:
                self._game.record_presence(character.seat, now_ms)

    async def _list_ready_seats(
        self, room: sessions.Room, host: sessions.Seat
    ) -> tuple[sessions.Seat, ...]:
        """List who is going to play.

        Args:
            room: Room.
            host: Seat of who asks for the start.

        Returns:
            The seats, in order of arrival.

        Raises:
            LobbyError: If who asks is not the host, that many players cannot
                play with those AIs, or somebody has not finished.
        """
        seats = await self._shared.sessions.list_seats(self._id)
        if not any(s.id == host.id and s.is_host for s in seats):
            raise problems.LobbyError("not_host")
        if room.ais not in rules.list_allowed_ais(len(seats), rules.MAX_AIS):
            raise problems.LobbyError("invalid_options")
        if room.ais:
            ready = await self._shared.sessions.list_interviewed(self._id)
            if not ready.issuperset(s.id for s in seats):
                raise problems.LobbyError("not_ready")
        return seats

    async def _deal(
        self, room: sessions.Room, host: sessions.Seat, lease: sessions.Lease
    ) -> games.Saved:
        """Deal the roles and save them, which closes the room to others.

        Args:
            room: Room.
            host: Seat of who asks for the start.
            lease: Permission to write.

        Returns:
            The match.

        Raises:
            LobbyError: If the players changed and cannot play anymore.
        """
        for _ in range(_DEAL_TRIES):
            seats = await self._list_ready_seats(room, host)
            saved = games.create_saved(
                match_engine.create_match(
                    [
                        match_engine.Player(str(s.id), s.name, s.color)
                        for s in seats
                    ],
                    room.lives,
                    room.ais,
                    secrets.token_hex(_SEED_BYTES),
                    self._shared.read_clock(),
                    self._used_topics,
                )
            )
            if not await self._shared.rooms.save_state(
                lease, games.write_saved(saved), self._get_life_left()
            ):
                break
            # Deal again if somebody entered just before the room closed.
            found = await self._shared.sessions.list_seats(self._id)
            if {s.id for s in found} == {s.id for s in seats}:
                return saved
        raise problems.LobbyError("unavailable")

    async def _undo_start(self, lease: sessions.Lease) -> None:
        """Leave the room waiting, as before a start that failed.

        Args:
            lease: Permission to write.
        """
        await self._open_again(lease)
        await self._shared.keeper.release(self._id)
        await self._show_lobby()

    async def _open_again(self, lease: sessions.Lease) -> None:
        """Make the room wait for players, with a new code.

        Args:
            lease: Permission to write.

        Raises:
            LobbyError: If there is no free code.
        """
        for _ in range(_CODE_TRIES):
            try:
                await self._shared.rooms.open_again(lease, tokens.create_code())
            except sessions.CodeTakenError:
                continue
            return
        raise problems.LobbyError("unavailable")

    async def _prepare_rematch(self, seat: sessions.Seat) -> None:
        """Go back to the waiting room.

        Args:
            seat: Seat of who asks.

        Raises:
            LobbyError: If the match has not ended or it is not their decision.
        """
        if self._game is None:
            room = await self._shared.rooms.find(self._id)
            # Do nothing when two players ask for it at once.
            if room and room.status == "waiting":
                return
            raise problems.LobbyError("unavailable")
        if self._game.match.phase != "reveal":
            raise problems.LobbyError("match_started")
        assert self._lease
        seats = await self._shared.sessions.list_seats(self._id)
        is_host = any(s.id == seat.id and s.is_host for s in seats)
        has_host = any(s.is_host and s.id in self._connections for s in seats)
        if has_host and not is_host:
            raise problems.LobbyError("not_host")
        for other in seats:
            if other.id != seat.id and self._has_gone(other):
                await self._shared.sessions.remove_seat(other.id)
        await self._shared.keeper.release(self._id)
        await self._finish_copy()
        await self._open_again(self._lease)
        self._used_topics = topics.remember_topics(
            self._used_topics, self._game.match.topics
        )
        self._game.stop()
        self._game = None
        self._lease = None
        await self._show_lobby()

    def _has_gone(self, seat: sessions.Seat) -> bool:
        """Tell whether a player has been away for too long to play again.

        Args:
            seat: Their seat.

        Returns:
            Whether they have.
        """
        assert self._game
        character = match_state.find_by_seat(self._game.match, str(seat.id))
        if seat.id in self._connections or character is None:
            return False
        absent_ms = character.absent_since_ms
        limit_ms = rules.ABSENCE_LIMIT_S * _MS
        return not character.has_person or (
            absent_ms is not None
            and self._shared.read_clock() - absent_ms >= limit_ms
        )
