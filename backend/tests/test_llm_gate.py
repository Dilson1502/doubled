"""Test that every room shares the limits of the model without colliding."""

import asyncio
import collections
from collections.abc import Awaitable
from collections.abc import Callable
import datetime
import time
import uuid

import pytest

from src.clients.llm import errors
from src.clients.llm import simulated
from src.config import settings
from src.io.schemas import llm
from src.io.schemas import quota
from src.services.ai import gate as gates
from src.services.ai import quota as keepers

_ROOMS = tuple(uuid.UUID(int=i) for i in range(6))
_SOON_S = 5.0


class _Ledger:
    """Count in memory, with the permits that a test wants."""

    def __init__(self, permits: list[quota.Permit] | None = None) -> None:
        """Create the ledger.

        Args:
            permits: Answers to give first. Every later call is granted.
        """
        self.permits = collections.deque(permits or [])
        self.outcomes: list[llm.Outcome] = []
        self.is_broken = False
        self.reservation = quota.Reservation(True, 50, 0, None)
        self.reserved: list[int] = []

    async def spend(
        self, call_id: uuid.UUID, room_id: uuid.UUID, priority: llm.Priority
    ) -> quota.Permit:
        """Give the next permit.

        Args:
            call_id: Not used.
            room_id: Not used.
            priority: Not used.

        Returns:
            The permit.

        Raises:
            OSError: If the database is broken.
        """
        if self.is_broken:
            raise OSError("the database is down")
        if self.permits:
            return self.permits.popleft()
        return quota.Permit(is_granted=True)

    async def record(
        self, call_id: uuid.UUID, result: llm.LlmResult, duration_ms: int
    ) -> None:
        """Keep how a call ended.

        Args:
            call_id: Not used.
            result: Result.
            duration_ms: Not used.
        """
        self.outcomes.append(result.outcome)

    async def reserve(
        self,
        room_id: uuid.UUID,
        *,
        calls: int,
        ais: int,
        max_ais: int,
        provider_calls_left: int | None,
        duration: datetime.timedelta,
    ) -> quota.Reservation:
        """Give the reservation of the test.

        Args:
            room_id: Not used.
            calls: Calls of the match.
            ais: Not used.
            max_ais: Not used.
            provider_calls_left: Not used.
            duration: Not used.

        Returns:
            The reservation.
        """
        self.reserved.append(calls)
        return self.reservation

    async def release(self, room_id: uuid.UUID) -> None:
        """Do nothing.

        Args:
            room_id: Not used.
        """


class _HeldProvider(simulated.SimulatedProvider):
    """Answer nothing until the test lets it."""

    def __init__(self) -> None:
        """Create the provider, closed."""
        super().__init__()
        self.is_open = asyncio.Event()

    async def complete(self, request: llm.ChatRequest) -> llm.ChatReply:
        """Answer once it is open.

        Args:
            request: Conversation.

        Returns:
            The answer.
        """
        reply = await super().complete(request)
        await self.is_open.wait()
        return reply


async def _wait_until_idle() -> None:
    """Let the other tasks advance as much as they can."""
    for _ in range(20):
        await asyncio.sleep(0)


def _create_call(
    room: int = 0,
    character: str = "a",
    priority: llm.Priority = 3,
    seconds: float = _SOON_S,
    text: str = "",
) -> llm.LlmCall:
    """Create a call.

    Args:
        room: Number of the room.
        character: Character of the AI.
        priority: Order.
        seconds: Time until it expires.
        text: What it asks.

    Returns:
        The call.
    """
    return llm.LlmCall(
        room_id=_ROOMS[room],
        character=character,
        control=1,
        priority=priority,
        expires_at_ms=int((time.time() + seconds) * 1000),
        request=llm.ChatRequest(
            messages=(llm.ChatMessage("user", text or f"{room}{character}"),),
            max_tokens=10,
            temperature=0,
            timeout_s=_SOON_S,
        ),
    )


def _run(
    test: Callable[[gates.SharedLlmGate], Awaitable[None]],
    provider: simulated.SimulatedProvider,
    ledger: _Ledger,
) -> None:
    """Run a test with a gate, and close it.

    Args:
        test: What to do.
        provider: Model.
        ledger: Count.
    """

    async def run() -> None:
        """Create the gate inside of the loop."""
        gate = gates.SharedLlmGate(provider, ledger)
        try:
            await test(gate)
        finally:
            await gate.close()

    asyncio.run(run())


def _list_asked(provider: simulated.SimulatedProvider) -> list[str]:
    """List what reached the model, in order.

    Args:
        provider: Model.

    Returns:
        The texts.
    """
    return [request.messages[0].content for request in provider.requests]


def test_the_votes_go_first_and_the_rooms_alternate() -> None:
    provider = _HeldProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Fill the gate, and then ask for more.

        Args:
            gate: Gate.
        """
        first = [
            asyncio.create_task(gate.ask(_create_call(0, name)))
            for name in "abcd"
        ]
        await _wait_until_idle()
        rest = [
            asyncio.create_task(gate.ask(call))
            for call in (
                _create_call(0, "e"),
                _create_call(0, "f"),
                _create_call(1, "a"),
                _create_call(2, "a", 4),
                _create_call(3, "a", 1),
            )
        ]
        await _wait_until_idle()
        provider.is_open.set()
        results = await asyncio.gather(*first, *rest)
        assert {result.outcome for result in results} == {"answered"}

    _run(ask, provider, _Ledger())
    asked = _list_asked(provider)
    assert asked[4:] == ["3a", "1a", "0e", "0f", "2a"]


def test_it_never_sends_more_than_four_at_once() -> None:
    active = 0
    most = 0

    class _Provider(simulated.SimulatedProvider):
        """Count the calls that are on their way."""

        async def complete(self, request: llm.ChatRequest) -> llm.ChatReply:
            """Answer after a while.

            Args:
                request: Conversation.

            Returns:
                The answer.
            """
            nonlocal active, most
            active += 1
            most = max(most, active)
            await asyncio.sleep(0.01)
            active -= 1
            return await super().complete(request)

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask for thirty AIs.

        Args:
            gate: Gate.
        """
        calls = [_create_call(i % 6, str(i)) for i in range(30)]
        await asyncio.gather(*(gate.ask(call) for call in calls))

    _run(ask, _Provider(), _Ledger())
    assert most == gates.MAX_AT_ONCE


def test_a_newer_call_takes_the_place_of_the_one_that_waits() -> None:
    provider = _HeldProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask three times for the same AI.

        Args:
            gate: Gate.
        """
        tasks = []
        for text in ("one", "two", "three"):
            tasks.append(asyncio.create_task(gate.ask(_create_call(text=text))))
            await _wait_until_idle()
        await _wait_until_idle()
        provider.is_open.set()
        results = await asyncio.gather(*tasks)
        assert [result.outcome for result in results] == [
            "answered",
            "discarded",
            "answered",
        ]

    _run(ask, provider, _Ledger())
    assert _list_asked(provider) == ["one", "three"]


def test_a_late_call_is_not_sent() -> None:
    provider = simulated.SimulatedProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask for something that expires before its turn.

        Args:
            gate: Gate.
        """
        started = time.monotonic()
        result = await gate.ask(_create_call(seconds=1.2))
        assert result.outcome == "discarded"
        assert time.monotonic() - started < 1

    _run(ask, provider, _Ledger([quota.Permit(False, 30)]))
    assert not provider.requests


def test_a_full_minute_only_delays_the_call() -> None:
    provider = simulated.SimulatedProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask when there is no room in the minute.

        Args:
            gate: Gate.
        """
        started = time.monotonic()
        result = await gate.ask(_create_call())
        assert result.outcome == "answered"
        assert time.monotonic() - started >= 0.1

    _run(ask, provider, _Ledger([quota.Permit(False, 0.1)]))


def test_without_quota_nothing_is_sent() -> None:
    provider = simulated.SimulatedProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask when the calls of the match are over.

        Args:
            gate: Gate.
        """
        assert (await gate.ask(_create_call())).outcome == "limited"

    _run(ask, provider, _Ledger([quota.Permit(False)]))
    assert not provider.requests


def test_a_refusal_for_limits_stops_every_room() -> None:
    provider = simulated.SimulatedProvider([llm.LlmRateLimitError(60)])
    ledger = _Ledger()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask from another room after the refusal.

        Args:
            gate: Gate.
        """
        assert (await gate.ask(_create_call(0))).outcome == "limited"
        late = await gate.ask(_create_call(1, seconds=1.1))
        assert late.outcome == "discarded"

    _run(ask, provider, ledger)
    assert len(provider.requests) == 1
    assert ledger.outcomes == ["limited"]


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (errors.LlmTimeoutError("x"), "timed_out"),
        (errors.LlmInvalidAnswerError("x"), "invalid"),
        (llm.LlmError("x"), "refused"),
    ],
)
def test_five_failures_in_a_row_stop_the_calls(
    error: llm.LlmError, outcome: llm.Outcome
) -> None:
    provider = simulated.SimulatedProvider([error])

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Fail five times and try once more.

        Args:
            gate: Gate.
        """
        for _ in range(5):
            assert (await gate.ask(_create_call())).outcome == outcome
        late = await gate.ask(_create_call(seconds=1.1))
        assert late.outcome == "discarded"

    _run(ask, provider, _Ledger())
    assert len(provider.requests) == 5


def test_a_slow_model_does_not_hold_the_game() -> None:
    provider = simulated.SimulatedProvider(delay_s=30)

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask a model that never answers in time.

        Args:
            gate: Gate.
        """
        result = await gate.ask(_create_call(seconds=1.2))
        assert result.outcome == "timed_out"

    _run(ask, provider, _Ledger())


def test_without_the_ledger_nothing_is_sent_and_nothing_breaks() -> None:
    provider = simulated.SimulatedProvider()
    ledger = _Ledger()
    ledger.is_broken = True

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Ask when Postgres is down.

        Args:
            gate: Gate.
        """
        result = await gate.ask(_create_call(seconds=1.1))
        assert result.outcome == "discarded"

    _run(ask, provider, ledger)
    assert not provider.requests


def test_a_cancelled_call_leaves_the_line() -> None:
    provider = _HeldProvider()

    async def ask(gate: gates.SharedLlmGate) -> None:
        """Remove a call that waits behind another one.

        Args:
            gate: Gate.
        """
        first = asyncio.create_task(gate.ask(_create_call(text="one")))
        await _wait_until_idle()
        second = asyncio.create_task(gate.ask(_create_call(text="two")))
        await _wait_until_idle()
        second.cancel()
        provider.is_open.set()
        assert (await first).outcome == "answered"
        await _wait_until_idle()

    _run(ask, provider, _Ledger())
    assert _list_asked(provider) == ["one"]


def _reserve(found: quota.Reservation, ais: int = 1) -> tuple[object, _Ledger]:
    """Reserve the calls of a match.

    Args:
        found: What the ledger answers.
        ais: AIs of the match.

    Returns:
        The problem, if there is any, and the ledger.
    """
    ledger = _Ledger()
    ledger.reservation = found
    llm_settings = settings.LlmSettings(
        "simulated", "", "", 18, 50, 40, api_key=""
    )
    keeper = keepers.QuotaKeeper(
        ledger, simulated.SimulatedProvider(), llm_settings
    )
    return asyncio.run(keeper.reserve(_ROOMS[0], ais)), ledger


def test_a_match_reserves_all_its_calls() -> None:
    problem, ledger = _reserve(quota.Reservation(True, 50, 0, None))
    assert problem is None
    assert ledger.reserved == [40]
    problem, ledger = _reserve(quota.Reservation(False, 0, 3, None), ais=0)
    assert problem is None
    assert not ledger.reserved


def test_the_host_learns_which_limit_was_reached() -> None:
    problem, _ = _reserve(quota.Reservation(False, 39, 0, 123))
    assert problem is not None
    assert getattr(problem, "reason", None) == "day"
    assert getattr(problem, "max_ais", None) == 0
    # Check that it is the next midnight of UTC, which is a whole day.
    retry_at_ms = getattr(problem, "retry_at_ms", 0)
    assert retry_at_ms % 86_400_000 == 0
    assert retry_at_ms > time.time() * 1000
    problem, _ = _reserve(quota.Reservation(False, 500, 3, 123))
    assert getattr(problem, "reason", None) == "pace"
    assert getattr(problem, "retry_at_ms", None) == 123
