"""Translate between the WebSocket and the live rooms."""

import asyncio
import contextlib
import logging
from typing import Final
import urllib.parse

import fastapi

from src.api import rooms
from src.services.rooms import connection as connections
from src.services.rooms import hub as hub_lib

# Give a slow network this time to receive the reason of the end.
_FAREWELL_S: Final = 2.0
# Take a browser for lost after this time without a message. It sends a
# heartbeat every 10 seconds.
_SILENCE_S: Final = 25.0

router = fastapi.APIRouter()
_logger = logging.getLogger(__name__)


def _is_same_site(socket: fastapi.WebSocket) -> bool:
    """Tell whether the page that opens the connection is the one of the game.

    The browser sends the cookie even when another page opens it. The port is
    not compared, because the proxy does not tell it.

    Args:
        socket: Connection.

    Returns:
        Whether it is. A program without a page sends no origin, and it has no
        cookies of other people either.
    """
    origin = socket.headers.get("origin")
    if origin is None:
        return True
    host = urllib.parse.urlsplit(f"//{socket.headers.get('host', '')}")
    return urllib.parse.urlsplit(origin).hostname == host.hostname


async def _send_all(
    socket: fastapi.WebSocket, connection: connections.Connection
) -> None:
    """Send what the room leaves ready, until the connection ends.

    Args:
        socket: Connection.
        connection: What waits to be sent.
    """
    try:
        while True:
            await socket.send_text(await connection.take())
    except connections.ClosedError as error:
        await socket.close(error.code)


async def _receive_all(
    socket: fastapi.WebSocket,
    connection: connections.Connection,
    hub: hub_lib.Hub,
) -> None:
    """Give the room what the browser sends, until it is gone.

    Args:
        socket: Connection.
        connection: The browser.
        hub: Live rooms.
    """
    while True:
        try:
            async with asyncio.timeout(_SILENCE_S):
                text = await socket.receive_text()
        except TimeoutError:
            return
        await hub.receive(connection, text)


@router.websocket("/api/v1/play")
async def play(socket: fastapi.WebSocket) -> None:
    """Connect a browser with its room, whether it waits or plays.

    Args:
        socket: Connection. Its cookie says who the player is.
    """
    if not _is_same_site(socket):
        await socket.close()
        return
    await socket.accept()
    hub: hub_lib.Hub = socket.app.state.hub
    try:
        connection = await hub.connect(socket.cookies.get(rooms.COOKIE))
    except Exception as error:  # Ask the browser to come back later.
        _logger.warning("A connection failed: %s", type(error).__name__)
        await socket.close(connections.TRY_LATER)
        return
    if connection is None:
        await socket.close(connections.NO_SEAT)
        return
    sending = asyncio.create_task(_send_all(socket, connection))
    receiving = asyncio.create_task(_receive_all(socket, connection, hub))
    try:
        done, _ = await asyncio.wait(
            (sending, receiving), return_when=asyncio.FIRST_COMPLETED
        )
        for task in done:
            _note_failure(task)
        if sending not in done:
            connection.close(connections.TRY_LATER)
            await asyncio.wait((sending,), timeout=_FAREWELL_S)
    finally:
        sending.cancel()
        receiving.cancel()
        await asyncio.gather(sending, receiving, return_exceptions=True)
        with contextlib.suppress(Exception):
            await hub.disconnect(connection)


def _note_failure(task: asyncio.Task[None]) -> None:
    """Write the kind of an error that nobody expected.

    Args:
        task: Task that has ended.
    """
    error = task.exception()
    is_expected = error is None or isinstance(
        error, fastapi.WebSocketDisconnect | RuntimeError
    )
    if not is_expected:
        _logger.warning("A connection ended: %s", type(error).__name__)
