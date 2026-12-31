"""Send the calls of every room one by one, without passing the limits.

A failed call spends the quota too, so nothing is ever sent twice.
"""

import asyncio
import collections
import dataclasses
import logging
import time
from typing import Final
import uuid

from src.clients.llm import errors
from src.io.schemas import llm
from src.services import interfaces
from src.services.ai import ports

MAX_AT_ONCE: Final = 4

# Drop a call when there is no time left for an answer.
_MIN_ANSWER_S: Final = 1.0
# Never check the calls that wait more often than this.
_MIN_REST_S: Final = 0.01
# Stop every room for a while after a refusal without a time to come back, and
# twice as long after each one that follows.
_FIRST_PAUSE_S: Final = 15.0
_MAX_PAUSE_S: Final = 120.0
_FAILURES_BEFORE_PAUSE: Final = 5
_FAILURE_PAUSE_S: Final = 30.0
# Remember who was served last, to alternate the rooms and their AIs.
_REMEMBERED_TURNS = 64
_MS_PER_S = 1000

_LOG = logging.getLogger(__name__)

type _Player = tuple[uuid.UUID, str]


@dataclasses.dataclass(frozen=True, eq=False)
class _Ticket:
    """Hold a call that waits.

    Attributes:
        call: What to ask.
        result: Where its result will be.
    """

    call: llm.LlmCall
    result: asyncio.Future[llm.LlmResult]

    @property
    def player(self) -> _Player:
        """Tell which AI asks."""
        return self.call.room_id, self.call.character

    def compute_time_left_s(self) -> float:
        """Compute the time until the answer is useless.

        Returns:
            Seconds. They are negative when it is late.
        """
        return self.call.expires_at_ms / _MS_PER_S - time.time()

    def answer(self, result: llm.LlmResult) -> None:
        """Give the result to who waits for it, if it still waits.

        Args:
            result: How the call ended.
        """
        if not self.result.done():
            self.result.set_result(result)


class SharedLlmGate:
    """Order the calls by priority, and alternate the rooms that tie.

    Each AI has one call on its way and another one that waits. A newer one
    takes the place of the one that waits.
    """

    def __init__(
        self, provider: interfaces.LlmProvider, ledger: ports.CallLedger
    ) -> None:
        """Create the gate. A process must have only one.

        Args:
            provider: Model.
            ledger: Count that every process shares.
        """
        self._provider = provider
        self._ledger = ledger
        self._waiting: dict[_Player, _Ticket] = {}
        self._active: dict[_Player, asyncio.Task[None]] = {}
        self._turns: collections.deque[_Player] = collections.deque(
            maxlen=_REMEMBERED_TURNS
        )
        self._wake = asyncio.Event()
        self._dispatcher: asyncio.Task[None] | None = None
        self._paused_until = 0.0
        self._limits_in_a_row = 0
        self._failures_in_a_row = 0

    async def ask(self, call: llm.LlmCall) -> llm.LlmResult:
        """Wait for a turn and call the model.

        Args:
            call: What to ask, for whom and until when.

        Returns:
            The result. It never raises: a failure is a result too.
        """
        ticket = _Ticket(call, asyncio.get_running_loop().create_future())
        replaced = self._waiting.pop(ticket.player, None)
        if replaced:
            replaced.answer(llm.LlmResult("discarded"))
        self._waiting[ticket.player] = ticket
        self._wake.set()
        if self._dispatcher is None or self._dispatcher.done():
            self._dispatcher = asyncio.create_task(self._send_all())
        try:
            return await ticket.result
        finally:
            # Leave the line too when who asked was cancelled.
            if self._waiting.get(ticket.player) is ticket:
                del self._waiting[ticket.player]

    async def close(self) -> None:
        """Stop everything. The calls that wait end as discarded."""
        tasks = list(self._active.values())
        if self._dispatcher:
            tasks.append(self._dispatcher)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for ticket in list(self._waiting.values()):
            ticket.answer(llm.LlmResult("discarded"))
        self._waiting.clear()

    async def _send_all(self) -> None:
        """Send the calls while there is any that waits."""
        while self._waiting:
            self._wake.clear()
            self._drop_late()
            ticket = self._pick()
            if ticket is None:
                await self._wait_for_change()
                continue
            try:
                await self._send(ticket)
            except Exception as error:  # Keep the game alive without a count.
                _LOG.error("the ledger failed: %s", type(error).__name__)
                self._stop_for(_FAILURE_PAUSE_S)

    async def _wait_for_change(self) -> None:
        """Wait until something changes: a new call, an answer or the time."""
        moments = [t.compute_time_left_s() for t in self._waiting.values()]
        limit = min(moments, default=0.0) - _MIN_ANSWER_S
        pause = self._paused_until - time.monotonic()
        if pause > 0:
            limit = min(limit, pause)
        try:
            async with asyncio.timeout(max(_MIN_REST_S, limit)):
                await self._wake.wait()
        except TimeoutError:
            return

    def _drop_late(self) -> None:
        """Drop the calls that would be answered too late, unsent."""
        for player, ticket in list(self._waiting.items()):
            if ticket.compute_time_left_s() <= _MIN_ANSWER_S:
                del self._waiting[player]
                ticket.answer(llm.LlmResult("discarded"))

    def _pick(self) -> _Ticket | None:
        """Choose the next call.

        Returns:
            The one with the lowest priority number, of the room and the AI
            that have waited the most since their last turn. Nothing when no
            call can be sent now.
        """
        is_paused = time.monotonic() < self._paused_until
        if is_paused or len(self._active) >= MAX_AT_ONCE:
            return None
        ready = [t for p, t in self._waiting.items() if p not in self._active]
        last_player = {player: i for i, player in enumerate(self._turns)}
        last_room = {room: i for i, (room, _) in enumerate(self._turns)}
        return min(
            ready,
            key=lambda ticket: (
                ticket.call.priority,
                last_room.get(ticket.call.room_id, -1),
                last_player.get(ticket.player, -1),
            ),
            default=None,
        )

    async def _send(self, chosen: _Ticket) -> None:
        """Ask for a permit and send a call without waiting for its answer.

        Args:
            chosen: The next call.
        """
        call_id = uuid.uuid4()
        permit = await self._ledger.spend(
            call_id, chosen.call.room_id, chosen.call.priority
        )
        if not permit.is_granted and permit.retry_after_s is not None:
            self._stop_for(permit.retry_after_s)
            return
        # Take the newest call of this AI: it can have changed meanwhile.
        ticket = self._waiting.pop(chosen.player, None)
        if not permit.is_granted:
            if ticket:
                ticket.answer(llm.LlmResult("limited"))
            return
        self._turns.append(chosen.player)
        self._active[chosen.player] = asyncio.create_task(
            self._complete(call_id, chosen.player, ticket)
        )

    async def _complete(
        self, call_id: uuid.UUID, player: _Player, ticket: _Ticket | None
    ) -> None:
        """Call the model, give the result and save how it ended.

        Args:
            call_id: Identifier of the call.
            player: AI that asks.
            ticket: The call, or nothing when nobody waits for it any more.
        """
        started = time.monotonic()
        result = llm.LlmResult("discarded")
        try:
            if ticket:
                result = await self._call_provider(ticket)
        finally:
            if ticket:
                ticket.answer(result)
            del self._active[player]
            self._wake.set()
        duration_ms = round((time.monotonic() - started) * _MS_PER_S)
        try:
            await self._ledger.record(call_id, result, duration_ms)
        except Exception as error:  # Forget a number rather than stop the game.
            _LOG.error("a call was not saved: %s", type(error).__name__)

    async def _call_provider(self, ticket: _Ticket) -> llm.LlmResult:
        """Call the model once and turn every failure into a result.

        Args:
            ticket: The call.

        Returns:
            The result.
        """
        request = ticket.call.request
        limit_s = min(request.timeout_s, ticket.compute_time_left_s())
        try:
            async with asyncio.timeout(max(0.0, limit_s)):
                reply = await self._provider.complete(request)
        except llm.LlmRateLimitError as error:
            self._limits_in_a_row += 1
            pause_s = _FIRST_PAUSE_S * 2 ** (self._limits_in_a_row - 1)
            self._stop_for(error.retry_after_s or min(pause_s, _MAX_PAUSE_S))
            return llm.LlmResult("limited")
        except (TimeoutError, errors.LlmTimeoutError):
            return self._note_failure("timed_out")
        except errors.LlmInvalidAnswerError:
            return self._note_failure("invalid")
        except llm.LlmError as error:
            # Write its message, which only has a status: it tells a wrong key
            # from a model that does not exist.
            _LOG.warning("the model failed: %s", error)
            return self._note_failure("refused")
        except Exception as error:
            _LOG.warning("the model failed: %s", type(error).__name__)
            return self._note_failure("refused")
        self._limits_in_a_row = 0
        self._failures_in_a_row = 0
        return llm.LlmResult("answered", reply)

    def _note_failure(self, outcome: llm.Outcome) -> llm.LlmResult:
        """Count a failure, and pause every room after several in a row.

        Args:
            outcome: Kind of failure.

        Returns:
            The result.
        """
        self._failures_in_a_row += 1
        if self._failures_in_a_row >= _FAILURES_BEFORE_PAUSE:
            self._failures_in_a_row = 0
            self._stop_for(_FAILURE_PAUSE_S)
        return llm.LlmResult(outcome)

    def _stop_for(self, seconds: float) -> None:
        """Stop sending calls for a while.

        Args:
            seconds: How long, from now.
        """
        self._paused_until = max(self._paused_until, time.monotonic() + seconds)
        _LOG.info("the calls to the model stop for %.0f s", seconds)
