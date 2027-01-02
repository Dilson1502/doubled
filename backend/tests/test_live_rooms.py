"""Test the matches in real time, with several players connected at once."""

import asyncio
import datetime

import pytest
from tests import match_tools
from tests import room_tools

from src.config import rules
from src.io.schemas import events
from src.io.schemas import views
from src.services.lobby import problems
from src.services.rooms import connection as connections
from src.services.rooms import live_room
from src.services.rooms import replacement

pytestmark = pytest.mark.anyio

_SHORT_LIFE = datetime.timedelta(seconds=2)


@pytest.fixture(name="tables")
def _tables() -> room_tools.Tables:
    """Create an empty database.

    Returns:
        The tables.
    """
    return room_tools.Tables()


@pytest.fixture(name="process")
def _process(tables: room_tools.Tables) -> room_tools.Process:
    """Start a server.

    Args:
        tables: What the database holds.

    Returns:
        The server.
    """
    return room_tools.Process(tables)


def _set_durations(
    monkeypatch: pytest.MonkeyPatch, map_s: int, meeting_s: int = 0
) -> None:
    """Shorten the phases.

    Args:
        monkeypatch: Changes the constants.
        map_s: Seconds of the map.
        meeting_s: Seconds of the meeting.
    """
    monkeypatch.setattr(rules, "MAP_S", map_s)
    monkeypatch.setattr(rules, "TOPIC_S", 0)
    monkeypatch.setattr(rules, "MEETING_S", meeting_s)
    monkeypatch.setattr(rules, "VOTE_S", 0)
    monkeypatch.setattr(rules, "RESULT_S", 0)


def _find_replaced(phones: list[room_tools.Phone]) -> room_tools.Phone | None:
    """Find who was replaced.

    Args:
        phones: Players.

    Returns:
        The player, if there is one.
    """
    for phone in phones:
        found = [e.own for e in phone.list_all(events.SecretsChanged)]
        found += [e.view.own for e in phone.list_all(events.ViewReplaced)]
        if any(own.standing == "replaced" for own in found):
            return phone
    return None


async def test_the_waiting_room_changes_for_everybody(
    process: room_tools.Process,
) -> None:
    host, guest = (await room_tools.fill_room(process, 4, 1))[:2]
    await host.connect(process)
    await guest.connect(process)
    await room_tools.wait_until(
        lambda: len(host.list_all(events.LobbyChanged)) == 2
    )
    await process.hub.leave(guest.cookie)
    await room_tools.wait_until(lambda: guest.code == connections.NO_SEAT)
    await room_tools.wait_until(
        lambda: len(host.list_all(events.LobbyChanged)) == 3
    )
    lobby = host.list_all(events.LobbyChanged)[-1].lobby
    assert [seat.name for seat in lobby.seats] == ["P0", "P2", "P3"]


async def test_only_a_host_with_everybody_ready_starts(
    process: room_tools.Process, tables: room_tools.Tables
) -> None:
    phones = await room_tools.fill_room(process, 4, 1)
    with pytest.raises(problems.LobbyError, match="not_host"):
        await process.hub.start(phones[1].cookie)
    seat_id, interview = tables.interviews.popitem()
    with pytest.raises(problems.LobbyError, match="not_ready"):
        await process.hub.start(phones[0].cookie)
    tables.interviews[seat_id] = interview
    process.ledger.is_empty = True
    with pytest.raises(problems.LobbyError, match="ai_quota") as caught:
        await process.hub.start(phones[0].cookie)
    assert caught.value.quota is not None
    process.ledger.is_empty = False
    await process.hub.start(phones[0].cookie)
    with pytest.raises(problems.LobbyError, match="match_started"):
        await process.hub.start(phones[0].cookie)
    await process.hub.close()


async def test_a_whole_match_reaches_the_end(
    process: room_tools.Process, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_durations(monkeypatch, 1)
    phones = await room_tools.start_match(process, 4, 1)
    await room_tools.wait_until(
        lambda: all(p.list_all(events.MatchEnded) for p in phones)
    )
    replaced = _find_replaced(phones)
    assert replaced
    for phone in phones:
        # Follow the numbers and the content as a browser does.
        first = phone.events.index(phone.list_all(events.ViewReplaced)[0])
        browser = match_tools.Browser()
        for before, event in zip(
            phone.events[first:], phone.events[first + 1 :], strict=False
        ):
            assert event.n == before.n + 1
        for event in phone.events[first:]:
            browser.receive(event)
        if phone is not replaced:
            owns = [e.own for e in phone.list_all(events.SecretsChanged)]
            assert all(own.ais == () for own in owns)
    assert not process.ledger.reserved
    await process.hub.close()


async def test_nobody_is_told_about_a_lost_connection(
    process: room_tools.Process,
) -> None:
    phones = await room_tools.start_match(process, 4, 1)
    counts = [len(p.events) for p in phones[1:]]
    await phones[0].drop()
    await phones[0].connect(process)
    await room_tools.wait_until(lambda: bool(phones[0].events))
    assert isinstance(phones[0].events[0], events.ViewReplaced)
    assert [len(p.events) for p in phones[1:]] == counts
    await process.hub.close()


async def test_whoever_does_not_come_back_leaves(
    process: room_tools.Process, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rules, "ABSENCE_LIMIT_S", 1)
    phones = await room_tools.start_match(process, 5, 0)
    await phones[4].drop()
    await room_tools.wait_until(
        lambda: (
            bool(phones[0].list_all(events.StatusChanged))
            or bool(phones[0].list_all(events.MatchEnded))
        )
    )
    await process.hub.close()


async def test_the_last_window_wins(process: room_tools.Process) -> None:
    phones = await room_tools.start_match(process, 4, 1)
    other = room_tools.Phone(phones[0].cookie)
    await other.connect(process)
    await room_tools.wait_until(
        lambda: phones[0].code == connections.OPENED_ELSEWHERE
    )
    # Ignore the farewell of the first one, which comes later.
    await phones[0].drop()
    await other.send("move", to={"x": 3, "y": 3})
    await room_tools.wait_until(
        lambda: bool(other.list_all(events.CharacterWalked))
    )
    await process.hub.close()


async def test_another_process_continues_the_match(
    process: room_tools.Process, tables: room_tools.Tables
) -> None:
    phones = await room_tools.start_match(process, 4, 1)
    await phones[0].send("talk", text="hola gente")
    left_ms = (
        phones[0].get_view().phase_ends_at_ms - phones[0].get_view().now_ms
    )
    gen = phones[0].events[-1].gen
    await process.hub.close()
    await room_tools.wait_until(
        lambda: all(p.code == connections.RESTART for p in phones)
    )
    await asyncio.sleep(1.5)
    successor = room_tools.Process(tables)
    await asyncio.gather(*(p.connect(successor) for p in phones))
    await room_tools.wait_until(
        lambda: all(p.list_all(events.ViewReplaced) for p in phones)
    )
    view = phones[1].get_view()
    assert [line.text for line in view.chat] == ["hola gente"]
    assert phones[1].events[0].gen > gen
    # Lose almost nothing of the phase, although nobody played for a while.
    assert left_ms - 1_000 < view.phase_ends_at_ms - view.now_ms <= left_ms
    await successor.hub.close()


async def test_a_process_that_dies_loses_the_room(
    process: room_tools.Process,
    tables: room_tools.Tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(live_room, "_LEASE", datetime.timedelta(seconds=3))
    phones = await room_tools.start_match(process, 4, 1)
    # Stop renewing without saying goodbye.
    monkeypatch.setattr(live_room, "_SAVE_MS", 60_000)
    await asyncio.sleep(2.2)
    successor = room_tools.Process(tables)
    other = room_tools.Phone(phones[0].cookie)
    await other.connect(successor)
    assert not other.events
    await room_tools.wait_until(
        lambda: bool(other.list_all(events.ViewReplaced))
    )
    # Let the old one find out as soon as it tries to write.
    await process.hub.leave(phones[3].cookie)
    await room_tools.wait_until(lambda: phones[1].code == connections.RESTART)
    await successor.hub.close()


async def test_a_phase_waits_for_the_database(
    process: room_tools.Process,
    tables: room_tools.Tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_durations(monkeypatch, map_s=1, meeting_s=60)
    phones = await room_tools.start_match(process, 4, 1)
    tables.is_down = True
    # Fail a single save: it is the shortest wait that players can notice.
    await room_tools.wait_until(lambda: tables.refused_saves > 0)
    assert all(p.get_phase() == (1, "map") for p in phones)
    tables.is_down = False
    await room_tools.wait_until(
        lambda: all(p.get_phase() == (1, "meeting") for p in phones)
    )
    view = phones[0].get_view()
    assert view.phase_ends_at_ms - view.now_ms > 59_000
    await process.hub.close()


async def test_an_ai_goes_on_without_its_person_and_after_a_restart(
    process: room_tools.Process,
    tables: room_tools.Tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_durations(monkeypatch, map_s=1, meeting_s=60)
    phones = await room_tools.start_match(process, 4, 1)
    await room_tools.wait_until(lambda: _find_replaced(phones) is not None)
    replaced = _find_replaced(phones)
    assert replaced
    name = f"P{phones.index(replaced)}"
    others = [p for p in phones if p is not replaced]
    await process.hub.leave(replaced.cookie)
    assert not any(p.list_all(events.StatusChanged) for p in others)
    await process.hub.close()
    successor = room_tools.Process(tables)
    for phone in others:
        await phone.connect(successor)
    await room_tools.wait_until(
        lambda: all(p.list_all(events.ViewReplaced) for p in others)
    )
    await others[0].send("talk", text=f"{name} donde estabas?")
    await room_tools.wait_until(
        lambda: len(others[1].list_all(events.CharacterSpoke)) == 2
    )
    # Remember the interview of somebody whose seat does not exist.
    prompt = str(successor.gate.calls[0].request.messages)
    assert f"secreto {phones.index(replaced)}" in prompt
    others_secrets = [f"secreto {phones.index(p)}" for p in others]
    assert not any(secret in prompt for secret in others_secrets)
    await successor.hub.close()


async def test_the_ai_answers_the_topic_like_the_others(
    process: room_tools.Process, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_durations(monkeypatch, map_s=1, meeting_s=60)
    monkeypatch.setattr(rules, "TOPIC_S", 2)
    monkeypatch.setattr(replacement, "_TOPIC_THINKING_S", (0.1, 0.2))
    phones = await room_tools.start_match(process, 4, 1)
    await room_tools.wait_until(
        lambda: all(p.list_all(events.AnswersShown) for p in phones)
    )
    replaced = _find_replaced(phones)
    assert replaced
    own = replaced.list_all(events.SecretsChanged)[-1].own
    for phone in phones:
        (shown,) = phone.list_all(events.AnswersShown)
        named = {a.character: a.named for a in shown.answers}
        assert named.pop(own.character) == own.topic_answer is not None
        assert set(named.values()) == {None}
    await process.hub.close()


async def test_a_rematch_keeps_the_players(
    process: room_tools.Process, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_durations(monkeypatch, 0)
    phones = await room_tools.start_match(process, 4, 1)
    await room_tools.wait_until(
        lambda: all(p.get_phase()[1] == "reveal" for p in phones)
    )
    with pytest.raises(problems.LobbyError, match="not_host"):
        await process.hub.prepare_rematch(phones[1].cookie)
    ids = {c.id for c in phones[0].get_view().characters}
    await process.hub.prepare_rematch(phones[0].cookie)
    await room_tools.wait_until(
        lambda: all(
            isinstance(p.events[-1], events.LobbyChanged) for p in phones
        )
    )
    lobby = phones[1].list_all(events.LobbyChanged)[-1].lobby
    assert lobby.can_start and len(lobby.seats) == 4
    _set_durations(monkeypatch, 60)
    await process.hub.start(phones[0].cookie)
    await room_tools.wait_until(lambda: phones[1].get_view().phase == "map")
    assert ids.isdisjoint(c.id for c in phones[1].get_view().characters)
    await process.hub.close()


async def test_repeated_fast_and_wrong_messages_do_nothing(
    process: room_tools.Process,
) -> None:
    phones = await room_tools.start_match(process, 4, 1)
    phone = phones[0]
    assert phone.connection
    text = '{"v":1,"id":"same","type":"talk","text":"hola"}'
    await process.hub.receive(phone.connection, text)
    await process.hub.receive(phone.connection, text)
    await phone.send("talk", text="otra vez")
    await process.hub.receive(phone.connection, "{" + "x" * 5_000)
    await phone.send("vote", impostor=None, ai=None)
    await room_tools.wait_until(
        lambda: len(phone.list_all(events.ActionRejected)) == 3
    )
    assert [e.code for e in phone.list_all(events.ActionRejected)] == [
        "too_fast",
        "invalid_message",
        "wrong_phase",
    ]
    assert len(phone.list_all(events.CharacterSpoke)) == 1
    await process.hub.close()


async def test_a_language_is_changed_without_telling_anybody(
    process: room_tools.Process, tables: room_tools.Tables
) -> None:
    phones = await room_tools.start_match(process, 4, 1)
    counts = [len(p.events) for p in phones]
    await phones[2].send("set_language", language="en")
    assert [g.language for g in tables.guests.values()].count("en") == 1
    assert [len(p.events) for p in phones] == counts
    await process.hub.close()


async def test_a_browser_that_does_not_read_is_cut() -> None:
    tables = room_tools.Tables()
    process = room_tools.Process(tables)
    phones = await room_tools.fill_room(process, 4, 1)
    connection = await process.hub.connect(phones[0].cookie)
    assert connection
    for _ in range(300):
        connection.reject(None, "too_fast", 0)
    with pytest.raises(connections.ClosedError) as caught:
        while True:
            await connection.take()
    assert caught.value.code == connections.TRY_LATER


def _shorten_notice(monkeypatch: pytest.MonkeyPatch) -> None:
    """Warn one second before a room closes.

    Args:
        monkeypatch: Changes the constants.
    """
    monkeypatch.setattr(rules, "CLOSING_NOTICE_S", 1)


def _list_notices(phone: room_tools.Phone) -> list[bool]:
    """List the notices that a player received.

    Args:
        phone: Player.

    Returns:
        Whether each one says that the room is going to close.
    """
    found = phone.list_all(events.ClosingChanged)
    return [event.left_ms is not None for event in found]


async def test_a_quiet_waiting_room_warns_and_closes(
    tables: room_tools.Tables, monkeypatch: pytest.MonkeyPatch
) -> None:
    _shorten_notice(monkeypatch)
    process = room_tools.Process(tables, _SHORT_LIFE)
    phones = (await room_tools.fill_room(process, 4, 0))[:2]
    for phone in phones:
        await phone.connect(process)

    async def send_alone() -> None:
        """Send what a browser sends without anybody touching it."""
        while True:
            await phones[0].send("heartbeat")
            await phones[0].send("set_language", language="en")
            await asyncio.sleep(0.1)

    beating = asyncio.create_task(send_alone())
    await room_tools.wait_until(
        lambda: all(_list_notices(p) == [True] for p in phones)
    )
    left_ms = phones[1].list_all(events.ClosingChanged)[0].left_ms
    assert left_ms and 0 < left_ms <= 1000
    await room_tools.wait_until(
        lambda: all(p.code == connections.CLOSED_QUIET for p in phones)
    )
    beating.cancel()
    assert not tables.rows


async def test_an_answer_to_the_notice_keeps_the_room(
    tables: room_tools.Tables, monkeypatch: pytest.MonkeyPatch
) -> None:
    _shorten_notice(monkeypatch)
    process = room_tools.Process(tables, _SHORT_LIFE)
    host, guest = (await room_tools.fill_room(process, 4, 0))[:2]
    await host.connect(process)
    await room_tools.wait_until(lambda: _list_notices(host) == [True])
    # Warn whoever comes now too, and do not count that they came back.
    await guest.connect(process)
    await room_tools.wait_until(lambda: _list_notices(guest) == [True])
    assert isinstance(guest.events[0], events.LobbyChanged)
    await guest.send("stay")
    await room_tools.wait_until(lambda: _list_notices(host) == [True, False])
    assert not host.list_all(events.ActionRejected)
    # Do the same when somebody changes the room over HTTP.
    await room_tools.wait_until(lambda: len(_list_notices(host)) == 3)
    await process.lobby.change_options(
        host.cookie, views.RoomOptions(lives=2, ais=0)
    )
    await room_tools.wait_until(
        lambda: _list_notices(host) == [True, False, True, False]
    )
    assert host.code is None
    await process.hub.close()


async def test_a_quiet_match_closes_and_an_action_keeps_it(
    tables: room_tools.Tables, monkeypatch: pytest.MonkeyPatch
) -> None:
    _shorten_notice(monkeypatch)
    process = room_tools.Process(tables, _SHORT_LIFE)
    phones = await room_tools.start_match(process, 5, 1)
    assert process.ledger.reserved
    await room_tools.wait_until(
        lambda: all(_list_notices(p) == [True] for p in phones)
    )
    await phones[0].send("talk", text="hola")
    await room_tools.wait_until(
        lambda: all(_list_notices(p) == [True, False] for p in phones)
    )
    # Keep the time that was left when another process takes the match.
    await process.hub.close()
    successor = room_tools.Process(tables, _SHORT_LIFE)
    await asyncio.gather(*(p.connect(successor) for p in phones))
    await room_tools.wait_until(
        lambda: all(_list_notices(p) == [True] for p in phones)
    )
    await room_tools.wait_until(
        lambda: all(p.code == connections.CLOSED_QUIET for p in phones)
    )
    assert not tables.rows
    assert not successor.ledger.reserved


async def test_an_ai_keeps_a_match_open_like_a_person(
    tables: room_tools.Tables, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_durations(monkeypatch, map_s=1, meeting_s=60)
    monkeypatch.setattr(rules, "CLOSING_NOTICE_S", 4)
    monkeypatch.setattr(rules, "TOPIC_S", 20)
    monkeypatch.setattr(replacement, "_TOPIC_THINKING_S", (2.0, 2.1))
    process = room_tools.Process(tables, datetime.timedelta(seconds=5))
    phones = await room_tools.start_match(process, 4, 1)
    # Do nothing else: only the answer of the AI can end the notice.
    await room_tools.wait_until(
        lambda: all(_list_notices(p)[:2] == [True, False] for p in phones)
    )
    await process.hub.close()
