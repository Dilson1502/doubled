"""Hold what waits to be sent to a browser, without knowing the network."""

import asyncio
from collections.abc import Iterable
from typing import Final

from src.io.schemas import events
from src.io.schemas import names
from src.io.schemas import sessions

# Tell the browser why the connection ends. See docs/PLAN.md.
NO_SEAT: Final = 4001
OPENED_ELSEWHERE: Final = 4002
CLOSED_QUIET: Final = 4003
RESTART: Final = 1012
TRY_LATER: Final = 1013

# Cut a browser that is this far behind. It comes back with a whole view.
_MAX_WAITING: Final = 256


class ClosedError(Exception):
    """Report that there is nothing else to send.

    Attributes:
        code: Closing code of the WebSocket.
    """

    def __init__(self, code: int) -> None:
        """Create the error.

        Args:
            code: Closing code.
        """
        super().__init__(code)
        self.code = code


class Connection:
    """Number and keep the events of a browser until they are sent.

    Attributes:
        seat: Seat of the player.
        language: Language of their screen.
        last_seen_ms: Time of their last message.
        needs_all: Whether the next thing to send is everything they can see.
        knows_closing: Whether its last news is that the room is going to close.
        next_n: Number of the next event.
    """

    def __init__(
        self, seat: sessions.Seat, language: names.Language, now_ms: int
    ) -> None:
        """Create the connection of a browser that knows nothing yet.

        Args:
            seat: Seat of the player.
            language: Language of their screen.
            now_ms: Current time.
        """
        self.seat = seat
        self.language = language
        self.last_seen_ms = now_ms
        self.needs_all = True
        self.knows_closing = False
        self.next_n = 1
        self._waiting: asyncio.Queue[str | None] = asyncio.Queue()
        self._code: int | None = None

    def send(self, found: Iterable[events.ServerEvent]) -> None:
        """Leave some events ready to be sent.

        Args:
            found: Events numbered from `next_n`.
        """
        for event in found:
            if self._code is not None:
                return
            if self._waiting.qsize() >= _MAX_WAITING:
                self.close(TRY_LATER)
                return
            self.next_n = event.n + 1
            self._waiting.put_nowait(event.model_dump_json())

    def reject(
        self, action: str | None, code: names.RejectionCode, gen: int
    ) -> None:
        """Tell the player that an action did nothing.

        Args:
            action: Identifier of the action, when it could be read.
            code: Reason.
            gen: Number of the process that has the room.
        """
        self.send([
            events.ActionRejected(
                gen=gen, n=self.next_n, action=action, code=code
            )
        ])

    def close(self, code: int) -> None:
        """End the connection, after sending what waits.

        Args:
            code: Closing code. Only the first one counts.
        """
        if self._code is None:
            self._code = code
            self._waiting.put_nowait(None)

    async def take(self) -> str:
        """Wait for the next message to send.

        Returns:
            The message, in JSON.

        Raises:
            ClosedError: If the connection has to end.
        """
        text = await self._waiting.get()
        if text is None:
            assert self._code is not None
            raise ClosedError(self._code)
        return text
