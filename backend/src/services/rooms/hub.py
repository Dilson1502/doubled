"""Find the live room of each player, and keep the rooms apart."""

import asyncio
import contextlib
import logging
from typing import Final
import uuid

import pydantic

from src.io.schemas import actions
from src.services.lobby import problems
from src.services.rooms import connection as connections
from src.services.rooms import live_room

# Refuse longer messages: the longest valid one is a line of the chat.
_MAX_MESSAGE_CHARS: Final = 2048
# Close before Docker loses its patience, after 10 seconds. Railway gives 30.
_CLOSING_S: Final = 6.0
# Look for the room again when it closes just before the request.
_TRIES: Final = 3

_ACTIONS: Final = pydantic.TypeAdapter[actions.ClientAction](
    actions.ClientAction
)
_logger = logging.getLogger(__name__)


class Hub:
    """Give each request to its room. A process must have only one hub."""

    def __init__(self, shared: live_room.Shared) -> None:
        """Start without rooms. The first request of each one opens it.

        Args:
            shared: What every room shares.
        """
        self._shared = shared
        self._rooms: dict[uuid.UUID, live_room.LiveRoom] = {}
        self._is_closing = False
        shared.lobby.listen(self.refresh)

    async def connect(
        self, cookie: str | None
    ) -> connections.Connection | None:
        """Attend the browser of a player.

        Args:
            cookie: Cookie of the browser, if it has one.

        Returns:
            The connection, or nothing when the browser has no seat.

        Raises:
            LobbyError: If the server is closing.
        """
        try:
            guest, seat = await self._shared.lobby.find_player(cookie)
        except problems.LobbyError:
            return None
        connection = connections.Connection(
            seat, guest.language, self._shared.read_clock()
        )
        for _ in range(_TRIES):
            room = self._open(seat.room_id)
            try:
                await room.connect(connection)
            except problems.LobbyError:
                continue
            return connection
        raise problems.LobbyError("unavailable")

    async def disconnect(self, connection: connections.Connection) -> None:
        """Forget a browser that is not there anymore.

        Args:
            connection: The browser.
        """
        room = self._rooms.get(connection.seat.room_id)
        if room:
            with contextlib.suppress(problems.LobbyError):
                await room.disconnect(connection)

    async def receive(
        self, connection: connections.Connection, text: str
    ) -> None:
        """Receive a message of a browser.

        Args:
            connection: The browser.
            text: What it sent.
        """
        connection.last_seen_ms = self._shared.read_clock()
        room = self._rooms.get(connection.seat.room_id)
        if room is None:
            return
        action = None
        if len(text) <= _MAX_MESSAGE_CHARS:
            # Never log the error: it has what the player wrote.
            with contextlib.suppress(pydantic.ValidationError):
                action = _ACTIONS.validate_json(text)
        if action is None:
            room.reject_message(connection)
        elif isinstance(action, actions.SetLanguage):
            connection.language = action.language
            await self._shared.sessions.save_language(
                connection.seat.guest_id, action.language
            )
        elif not isinstance(action, actions.Heartbeat):
            with contextlib.suppress(problems.LobbyError):
                await room.receive(connection, action)

    async def refresh(self, room_id: uuid.UUID) -> None:
        """Show a waiting room again to whoever is connected to it.

        Args:
            room_id: Room that changed.
        """
        room = self._rooms.get(room_id)
        if room is None:
            return
        try:
            await room.refresh()
        except Exception as error:  # Forget it: the change is saved.
            _logger.warning("A refresh failed: %s", type(error).__name__)

    async def start(self, cookie: str | None) -> None:
        """Start the match of the room of a player.

        Args:
            cookie: Cookie of their browser.

        Raises:
            LobbyError: If it cannot start.
        """
        _, seat = await self._shared.lobby.find_player(cookie)
        await self._open(seat.room_id).start(seat)

    async def prepare_rematch(self, cookie: str | None) -> None:
        """Take the room of a player back to waiting, after a match.

        Args:
            cookie: Cookie of their browser.

        Raises:
            LobbyError: If it cannot be done.
        """
        _, seat = await self._shared.lobby.find_player(cookie)
        await self._open(seat.room_id).prepare_rematch(seat)

    async def leave(self, cookie: str | None) -> None:
        """Take out a player, whether the room waits or plays.

        Args:
            cookie: Cookie of their browser.

        Raises:
            LobbyError: If they have no seat.
        """
        _, seat = await self._shared.lobby.find_player(cookie)
        await self._open(seat.room_id).leave(seat)

    async def close(self) -> None:
        """Save every match, so that another process continues them."""
        self._is_closing = True
        rooms = list(self._rooms.values())
        closings = [asyncio.create_task(room.close()) for room in rooms]
        if closings:
            await asyncio.wait(closings, timeout=_CLOSING_S)
        for closing in closings:
            closing.cancel()
        await asyncio.gather(*closings, return_exceptions=True)
        for room in list(self._rooms.values()):
            room.cancel()

    def _open(self, room_id: uuid.UUID) -> live_room.LiveRoom:
        """Return the live room, and start it if nobody was in it.

        Args:
            room_id: Room.

        Returns:
            The live room.

        Raises:
            LobbyError: If the server is closing.
        """
        if self._is_closing:
            raise problems.LobbyError("unavailable")
        room = self._rooms.get(room_id)
        if room is None:
            room = live_room.LiveRoom(room_id, self._shared, self._forget)
            self._rooms[room_id] = room
        return room

    def _forget(self, room_id: uuid.UUID) -> None:
        """Forget a live room that has ended.

        Args:
            room_id: Room.
        """
        self._rooms.pop(room_id, None)
