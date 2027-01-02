"""Let the players create a room, join it and prepare the match."""

from collections.abc import Awaitable
from collections.abc import Callable
import dataclasses
from typing import Final
from typing import get_args
import unicodedata
import uuid

from src.config import rules
from src.io.schemas import http
from src.io.schemas import names
from src.io.schemas import sessions
from src.io.schemas import views
from src.services import interfaces
from src.services.lobby import attempts
from src.services.lobby import problems
from src.services.lobby import tokens

_COLORS: Final[tuple[names.Color, ...]] = get_args(names.Color.__value__)
_CODE_TRIES: Final = 10
# Look at the room again this many times when others take a seat at once.
_SEAT_TRIES: Final = 2 * rules.MAX_PLAYERS

# Let several friends share a network, but nobody try every code.
_WINDOW_S: Final = 60
_MAX_WRONG_KEYS: Final = 20
_MAX_NEW_ROOMS: Final = 20


@dataclasses.dataclass(frozen=True)
class Entry:
    """Hold what a browser receives when it gets a seat.

    Attributes:
        cookie: Secret of the browser. It may be a new one.
        response: Link and waiting room.
    """

    cookie: str = dataclasses.field(repr=False)
    response: http.RoomResponse


def _normalize_name(name: str) -> str:
    """Simplify a name to what people tell apart when they read it.

    Args:
        name: Name of a player.

    Returns:
        The name without capitals or invisible characters.
    """
    folded = unicodedata.normalize("NFKC", name).casefold()
    return "".join(c for c in folded if unicodedata.category(c)[0] != "C")


def _check_name(name: str, seats: tuple[sessions.Seat, ...]) -> None:
    """Refuse a name that is not readable or that looks like another one.

    Args:
        name: Name of the new player.
        seats: Seats of the room.

    Raises:
        LobbyError: If the name is not valid or is taken.
    """
    normalized = _normalize_name(name)
    has_controls = any(unicodedata.category(c) == "Cc" for c in name)
    if not normalized.strip() or has_controls:
        raise problems.LobbyError("invalid_request")
    if normalized in {_normalize_name(seat.name) for seat in seats}:
        raise problems.LobbyError("name_taken")


def _choose_color(seats: tuple[sessions.Seat, ...]) -> names.Color:
    """Choose the first color that nobody has.

    Args:
        seats: Seats of the room.

    Returns:
        The color.

    Raises:
        LobbyError: If the room is full.
    """
    taken = {seat.color for seat in seats}
    free = [color for color in _COLORS if color not in taken]
    if len(seats) >= rules.MAX_PLAYERS or not free:
        raise problems.LobbyError("room_full")
    return free[0]


class Lobby:
    """Answer the requests of the waiting rooms."""

    def __init__(
        self,
        session_repository: interfaces.SessionRepository,
        room_repository: interfaces.RoomRepository,
        max_ais: int,
    ) -> None:
        """Keep what the requests need.

        Args:
            session_repository: Guests, seats and interviews.
            room_repository: Rooms.
            max_ais: AIs that a host can choose.
        """
        self._sessions = session_repository
        self._rooms = room_repository
        self._max_ais = max_ais
        self._wrong_keys = attempts.AttemptLimiter(_MAX_WRONG_KEYS, _WINDOW_S)
        self._new_rooms = attempts.AttemptLimiter(_MAX_NEW_ROOMS, _WINDOW_S)
        self._announce: Callable[[uuid.UUID], Awaitable[None]] | None = None

    def listen(self, announce: Callable[[uuid.UUID], Awaitable[None]]) -> None:
        """Set who is told that a waiting room has changed.

        Args:
            announce: Receives the room. It must not raise.
        """
        self._announce = announce

    async def create_room(
        self, request: http.CreateRoomRequest, cookie: str | None, address: str
    ) -> Entry:
        """Create a room, whose first player is the host.

        Args:
            request: Name, language, mode and options.
            cookie: Cookie of the browser, if it has one.
            address: Address of the network, to limit the attempts.

        Returns:
            The entry of the host.

        Raises:
            LobbyError: If the options are not valid, the guest already has a
                seat or the address created too many rooms.
        """
        if self._new_rooms.is_blocked(address):
            raise problems.LobbyError("too_many_attempts")
        _check_name(request.name, ())
        self._check_options(request.options)
        # Refuse the solo mode, which does not exist yet.
        if request.mode != "group":
            raise problems.LobbyError("invalid_options")
        guest = await self._find_guest(cookie)
        if guest and await self._sessions.find_seat(guest.id):
            raise problems.LobbyError("already_seated")
        self._new_rooms.record(address)
        guest, cookie = await self._identify(guest, cookie, request.language)
        room = await self._open_room(request.mode, request.options)
        seat = sessions.Seat(
            id=uuid.uuid4(),
            room_id=room.id,
            guest_id=guest.id,
            name=request.name,
            color=_COLORS[0],
            is_host=True,
        )
        try:
            await self._sessions.add_seat(seat)
        except sessions.SeatTakenError:
            # Delete the room of somebody who pressed the button twice.
            await self._rooms.delete(room.id)
            raise problems.LobbyError("already_seated") from None
        return await self._build_entry(cookie, room, seat)

    async def join_room(
        self, request: http.JoinRoomRequest, cookie: str | None, address: str
    ) -> Entry:
        """Give a seat to a player, or the same one when they come back.

        Args:
            request: Name, language and key of the room.
            cookie: Cookie of the browser, if it has one.
            address: Address of the network, to limit the attempts.

        Returns:
            The entry of the player.

        Raises:
            LobbyError: If the player cannot enter.
        """
        if self._wrong_keys.is_blocked(address):
            raise problems.LobbyError("too_many_attempts")
        found = await self._find_by_key(request.key)
        if found is None:
            self._wrong_keys.record(address)
            raise problems.LobbyError("room_not_found")
        guest = await self._find_guest(cookie)
        for _ in range(_SEAT_TRIES):
            room = await self._find_waiting_room(found.id)
            # Read the own seat last: a request sent twice must find it instead
            # of a name that is taken.
            seats = await self._sessions.list_seats(room.id)
            own = await self._sessions.find_seat(guest.id) if guest else None
            if own and own.room_id != room.id:
                raise problems.LobbyError("already_seated")
            if own is None:
                color = _choose_color(seats)
                _check_name(request.name, seats)
            guest, cookie = await self._identify(
                guest, cookie, request.language
            )
            if own is None:
                own = sessions.Seat(
                    id=uuid.uuid4(),
                    room_id=room.id,
                    guest_id=guest.id,
                    name=request.name,
                    color=color,
                    is_host=False,
                )
                try:
                    await self._sessions.add_seat(own)
                except sessions.SeatTakenError:
                    # Look again: the room says what changed.
                    continue
                await self._tell(room.id)
            return await self._build_entry(cookie, room, own)
        raise problems.LobbyError("room_full")

    async def get_lobby(self, cookie: str | None) -> views.LobbyView:
        """Show the waiting room of a player.

        Args:
            cookie: Cookie of the browser.

        Returns:
            The waiting room.

        Raises:
            LobbyError: If the player has no seat or the match started.
        """
        seat = await self._find_own_seat(cookie)
        return await self._build_view(
            await self._find_waiting_room(seat.room_id), seat
        )

    async def change_options(
        self, cookie: str | None, options: views.RoomOptions
    ) -> views.LobbyView:
        """Change the lives and the AIs, as the host.

        Args:
            cookie: Cookie of the browser.
            options: The new ones.

        Returns:
            The waiting room.

        Raises:
            LobbyError: If the player is not the host, the options are not valid
                or the match started.
        """
        seat = await self._find_own_seat(cookie)
        await self._find_waiting_room(seat.room_id)
        if not seat.is_host:
            raise problems.LobbyError("not_host")
        self._check_options(options)
        await self._rooms.save_options(seat.room_id, options.lives, options.ais)
        await self._tell(seat.room_id)
        return await self._build_view(
            await self._find_waiting_room(seat.room_id), seat
        )

    async def save_interview(
        self, cookie: str | None, request: http.InterviewRequest
    ) -> views.LobbyView:
        """Save the answers of a player, or replace them.

        Args:
            cookie: Cookie of the browser.
            request: Answers.

        Returns:
            The waiting room.

        Raises:
            LobbyError: If the player has no seat or the match started.
        """
        seat = await self._find_own_seat(cookie)
        room = await self._find_waiting_room(seat.room_id)
        # Remove the only character that Postgres does not accept.
        answers = tuple(text.replace("\0", "") for text in request.answers)
        await self._sessions.save_interview(
            seat.id, sessions.Interview(answers)
        )
        await self._tell(room.id)
        return await self._build_view(room, seat)

    async def find_player(
        self, cookie: str | None
    ) -> tuple[sessions.Guest, sessions.Seat]:
        """Find who a browser is and where they play.

        Args:
            cookie: Cookie of the browser, if it has one.

        Returns:
            The guest and their seat.

        Raises:
            LobbyError: If the browser is not known or has no seat.
        """
        guest = await self._find_guest(cookie)
        if guest is None:
            raise problems.LobbyError("no_session")
        seat = await self._sessions.find_seat(guest.id)
        if seat is None:
            raise problems.LobbyError("room_not_found")
        return guest, seat

    async def build_views(
        self, room_id: uuid.UUID
    ) -> dict[uuid.UUID, views.LobbyView]:
        """Build the waiting room that each player sees.

        Args:
            room_id: Room.

        Returns:
            The views, by seat. There are none if the room does not wait.
        """
        room = await self._rooms.find(room_id)
        if room is None or room.code is None:
            return {}
        seats = await self._sessions.list_seats(room_id)
        interviewed = await self._sessions.list_interviewed(room_id)
        return {
            seat.id: self._show_room(room, room.code, seats, interviewed, i)
            for i, seat in enumerate(seats)
        }

    async def _tell(self, room_id: uuid.UUID) -> None:
        """Tell that somebody changed a waiting room, which stays open.

        Args:
            room_id: Room.
        """
        await self._rooms.extend_life(room_id)
        if self._announce:
            await self._announce(room_id)

    def _check_options(self, options: views.RoomOptions) -> None:
        """Refuse more AIs than a room can have today.

        Whether they fit the players is checked when the match starts, because
        more players may come.

        Args:
            options: Options to check.

        Raises:
            LobbyError: If there are too many.
        """
        if options.ais > self._max_ais:
            raise problems.LobbyError("invalid_options")

    async def _find_guest(self, cookie: str | None) -> sessions.Guest | None:
        """Find who a browser is.

        Args:
            cookie: Cookie of the browser, if it has one.

        Returns:
            The guest, or nothing.
        """
        if not cookie:
            return None
        return await self._sessions.find_guest(tokens.compute_hash(cookie))

    async def _identify(
        self,
        guest: sessions.Guest | None,
        cookie: str | None,
        language: names.Language,
    ) -> tuple[sessions.Guest, str]:
        """Create the guest of a new browser, or save the language of another.

        Args:
            guest: Guest, if the browser is known.
            cookie: Its cookie.
            language: Language that the player uses now.

        Returns:
            The guest and the cookie.
        """
        if guest is None or cookie is None:
            cookie = tokens.create_cookie()
            guest = await self._sessions.create_guest(
                tokens.compute_hash(cookie), language
            )
        elif guest.language != language:
            await self._sessions.save_language(guest.id, language)
            guest = dataclasses.replace(guest, language=language)
        return guest, cookie

    async def _open_room(
        self, mode: names.Mode, options: views.RoomOptions
    ) -> sessions.Room:
        """Save a new room, with a code that no other one has.

        Args:
            mode: Mode of the match.
            options: Lives and AIs.

        Returns:
            The room.

        Raises:
            LobbyError: If there is no free code.
        """
        room_id = uuid.uuid4()
        invite_hash = tokens.compute_hash(tokens.compute_invite(room_id))
        for _ in range(_CODE_TRIES):
            room = sessions.Room(
                id=room_id,
                code=tokens.create_code(),
                invite_hash=invite_hash,
                mode=mode,
                lives=options.lives,
                ais=options.ais,
                status="waiting",
            )
            try:
                await self._rooms.create(room)
            except sessions.CodeTakenError:
                continue
            return room
        raise problems.LobbyError("unavailable")

    async def _find_by_key(self, key: str) -> sessions.Room | None:
        """Find a room by its code or by its link.

        Args:
            key: Short code or token of the link.

        Returns:
            The room, or nothing.
        """
        code = tokens.read_code(key)
        if code:
            return await self._rooms.find_by_code(code)
        return await self._rooms.find_by_invite(
            tokens.compute_hash(key.strip())
        )

    async def _find_waiting_room(self, room_id: uuid.UUID) -> sessions.Room:
        """Find a room, as long as its match has not started.

        Args:
            room_id: Room.

        Returns:
            The room.

        Raises:
            LobbyError: If it does not exist or does not wait anymore.
        """
        room = await self._rooms.find(room_id)
        if room is None or room.status == "closed":
            raise problems.LobbyError("room_not_found")
        if room.status == "playing":
            raise problems.LobbyError("match_started")
        return room

    async def _find_own_seat(self, cookie: str | None) -> sessions.Seat:
        """Find the seat of a browser.

        Args:
            cookie: Cookie of the browser, if it has one.

        Returns:
            The seat.

        Raises:
            LobbyError: If the browser is not known or has no seat.
        """
        _, seat = await self.find_player(cookie)
        return seat

    async def _build_entry(
        self, cookie: str, room: sessions.Room, seat: sessions.Seat
    ) -> Entry:
        """Build what a player receives with a seat.

        Args:
            cookie: Cookie of the browser.
            room: Room.
            seat: Seat of the player.

        Returns:
            The entry.
        """
        return Entry(
            cookie,
            http.RoomResponse(
                invite_token=tokens.compute_invite(room.id),
                lobby=await self._build_view(room, seat),
            ),
        )

    async def _build_view(
        self, room: sessions.Room, own: sessions.Seat
    ) -> views.LobbyView:
        """Build the waiting room that a player sees.

        Args:
            room: Room, which still waits.
            own: Seat of the player.

        Returns:
            The waiting room. It has no identifiers and no answers.

        Raises:
            LobbyError: If the player or the room left in the meantime.
        """
        seats = await self._sessions.list_seats(room.id)
        interviewed = await self._sessions.list_interviewed(room.id)
        positions = [i for i, seat in enumerate(seats) if seat.id == own.id]
        if room.code is None or not positions:
            raise problems.LobbyError("room_not_found")
        return self._show_room(
            room, room.code, seats, interviewed, positions[0]
        )

    def _show_room(
        self,
        room: sessions.Room,
        code: str,
        seats: tuple[sessions.Seat, ...],
        interviewed: frozenset[uuid.UUID],
        own_seat: int,
    ) -> views.LobbyView:
        """Show a waiting room, without identifiers or answers.

        Args:
            room: Room.
            code: Its short code.
            seats: Its seats.
            interviewed: Seats that finished the interview.
            own_seat: Position of the player who reads it.

        Returns:
            The waiting room.
        """
        shown = tuple(
            views.LobbySeat(
                name=seat.name,
                color=seat.color,
                is_host=seat.is_host,
                is_ready=room.ais == 0 or seat.id in interviewed,
            )
            for seat in seats
        )
        allowed_ais = rules.list_allowed_ais(len(seats), self._max_ais)
        return views.LobbyView(
            code=code,
            mode=room.mode,
            options=views.RoomOptions(lives=room.lives, ais=room.ais),
            allowed_ais=allowed_ais,
            seats=shown,
            own_seat=own_seat,
            can_start=room.ais in allowed_ais
            and all(seat.is_ready for seat in shown),
        )
