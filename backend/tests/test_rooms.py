"""Test the waiting rooms over HTTP, with a real database."""

import asyncio
from collections.abc import Awaitable
from collections.abc import Callable
import datetime
from typing import Any
import uuid

import fastapi
import httpx
import pytest

from src.io import postgres
from src.io.schemas import sessions

pytestmark = pytest.mark.anyio

_ROOMS = "/api/v1/rooms"
_ANSWERS = {"answers": ["a", "b", "c", "d"], "accepts_notice": True}
_MINUTE = datetime.timedelta(minutes=1)

type OpenBrowser = Callable[[], httpx.AsyncClient]


async def _create(
    browser: httpx.AsyncClient, name: str = "Dani", **changes: object
) -> httpx.Response:
    """Create a room.

    Args:
        browser: Browser of the host.
        name: Name of the host.
        **changes: Other fields of the body.

    Returns:
        The response.
    """
    body = {
        "name": name,
        "language": "es",
        "mode": "group",
        "options": {"lives": 2, "ais": 1},
    }
    return await browser.post(_ROOMS, json=body | changes)


async def _join(
    browser: httpx.AsyncClient, key: str, name: str
) -> httpx.Response:
    """Join a room.

    Args:
        browser: Browser of the player.
        key: Code or token.
        name: Name of the player.

    Returns:
        The response.
    """
    body = {"name": name, "language": "en", "key": key}
    return await browser.post(f"{_ROOMS}/join", json=body)


async def _fetch_lobby(browser: httpx.AsyncClient) -> dict[str, Any]:
    """Fetch the waiting room.

    Args:
        browser: Browser of a player.

    Returns:
        The waiting room.
    """
    response = await browser.get(f"{_ROOMS}/current")
    assert response.status_code == 200, response.text
    lobby: dict[str, Any] = response.json()
    return lobby


async def _query(
    app: fastapi.FastAPI, query: str, *values: object
) -> list[tuple[Any, ...]]:
    """Run a statement in the database.

    Args:
        app: Application, which has the connections.
        query: Statement that returns rows.
        *values: Its parameters.

    Returns:
        The rows.
    """
    pool: postgres.Pool = app.state.pool
    async with pool.connection() as connection:
        cursor = await connection.execute(query.encode(), values)
        return await cursor.fetchall()


async def _find_room_id(app: fastapi.FastAPI, code: str) -> uuid.UUID:
    """Find the identifier of a room, which no response has.

    Args:
        app: Application.
        code: Short code.

    Returns:
        The identifier.
    """
    room = await app.state.rooms.find_by_code(code)
    room_id: uuid.UUID = room.id
    return room_id


async def _start(app: fastapi.FastAPI, code: str) -> uuid.UUID:
    """Start the match of a room, as the engine will do.

    Args:
        app: Application.
        code: Short code.

    Returns:
        The identifier of the room.
    """
    room_id = await _find_room_id(app, code)
    claimed = await app.state.rooms.claim(room_id, uuid.uuid4(), _MINUTE)
    assert await app.state.rooms.save_state(
        claimed.lease, {"round": 1}, _MINUTE
    )
    return room_id


async def test_a_room_is_filled_until_it_can_start(
    open_browser: OpenBrowser,
) -> None:
    browsers = [open_browser() for _ in range(4)]
    created = (await _create(browsers[0])).json()
    keys = [created["lobby"]["code"].lower(), created["invite_token"]] * 2
    for browser, key, name in zip(
        browsers[1:], keys, ("Nico", "Caro", "Lucho"), strict=False
    ):
        response = await _join(browser, key, name)
        assert response.status_code == 200
        # Give the link also to who joined with the code.
        assert response.json()["invite_token"] == created["invite_token"]
    lobby = await _fetch_lobby(browsers[2])
    names = [seat["name"] for seat in lobby["seats"]]
    assert names == ["Dani", "Nico", "Caro", "Lucho"]
    assert [seat["is_host"] for seat in lobby["seats"]] == [True] + [False] * 3
    assert len({seat["color"] for seat in lobby["seats"]}) == 4
    assert lobby["own_seat"] == 2
    assert lobby["allowed_ais"] == [0, 1]
    assert not lobby["can_start"]
    for browser in browsers:
        response = await browser.put(
            f"{_ROOMS}/current/interview", json=_ANSWERS
        )
        assert response.status_code == 200
    assert (await _fetch_lobby(browsers[0]))["can_start"]


async def test_the_cookie_is_protected_and_only_its_hash_is_kept(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    browser = open_browser()
    header = (await _create(browser)).headers["set-cookie"]
    assert header.startswith("__Host-doubled=")
    for attribute in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"):
        assert attribute in header
    cookie = browser.cookies["__Host-doubled"].encode()
    rows = await _query(
        app, "SELECT 1 FROM live.guests WHERE cookie_hash = %s", cookie
    )
    assert not rows


async def test_no_response_has_an_identifier_or_an_answer(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host, player = open_browser(), open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    await _join(player, code, "Nico")
    secret = _ANSWERS | {"answers": ["pineapple"] * 4}
    await player.put(f"{_ROOMS}/current/interview", json=secret)
    room_id = await _find_room_id(app, code)
    seats = await app.state.sessions.list_seats(room_id)
    text = (await host.get(f"{_ROOMS}/current")).text
    assert "pineapple" not in text
    for hidden in (
        room_id,
        *(s.id for s in seats),
        *(s.guest_id for s in seats),
    ):
        assert str(hidden) not in text


async def test_coming_back_keeps_the_seat(open_browser: OpenBrowser) -> None:
    host, player = open_browser(), open_browser()
    created = (await _create(host)).json()
    await _join(player, created["invite_token"], "Nico")
    again = await _join(player, created["invite_token"], "Another")
    assert again.status_code == 200
    names = [seat["name"] for seat in again.json()["lobby"]["seats"]]
    assert names == ["Dani", "Nico"]


async def test_the_language_is_saved_and_nobody_else_sees_it(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host, player = open_browser(), open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    before = await _fetch_lobby(host)
    await _join(player, code, "Nico")
    room_id = await _find_room_id(app, code)
    languages = await _query(
        app,
        "SELECT g.language FROM live.guests g JOIN live.seats s"
        " ON s.guest_id = g.id WHERE s.room_id = %s ORDER BY s.joined_at",
        room_id,
    )
    assert languages == [("es",), ("en",)]
    after = await _fetch_lobby(host)
    assert before.keys() == after.keys()
    assert set(after["seats"][1]) == {"name", "color", "is_host", "is_ready"}


@pytest.mark.parametrize("name", ["Dani", "dani", " DANI ", "Da\u200bni"])
async def test_a_name_that_looks_the_same_is_taken(
    open_browser: OpenBrowser, name: str
) -> None:
    code = (await _create(open_browser())).json()["lobby"]["code"]
    response = await _join(open_browser(), code, name)
    assert response.json()["code"] == "name_taken"


@pytest.mark.parametrize("name", ["\u200b", "a\nb", "a\0b"])
async def test_a_name_that_cannot_be_read_is_refused(
    open_browser: OpenBrowser, name: str
) -> None:
    response = await _create(open_browser(), name)
    assert response.json()["code"] == "invalid_request"


async def test_many_players_at_once_never_share_a_color_or_overfill(
    open_browser: OpenBrowser,
) -> None:
    host = open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    responses = await asyncio.gather(
        *(_join(open_browser(), code, f"Player {i}") for i in range(12))
    )
    statuses = sorted(response.status_code for response in responses)
    assert statuses == [200] * 7 + [409] * 5
    seats = (await _fetch_lobby(host))["seats"]
    assert len({seat["color"] for seat in seats}) == 8


async def test_pressing_twice_gives_a_single_seat(
    open_browser: OpenBrowser,
) -> None:
    code = (await _create(open_browser())).json()["lobby"]["code"]
    player = open_browser()
    await _create(player)
    await player.delete(f"{_ROOMS}/current/seat")
    responses = await asyncio.gather(
        *(_join(player, code, "Nico") for _ in range(4))
    )
    assert {response.status_code for response in responses} == {200}
    assert len((await _fetch_lobby(player))["seats"]) == 2


async def test_a_guest_has_a_single_seat(open_browser: OpenBrowser) -> None:
    host, other = open_browser(), open_browser()
    await _create(host)
    code = (await _create(other)).json()["lobby"]["code"]
    assert (await _create(host)).json()["code"] == "already_seated"
    response = await _join(host, code, "Nico")
    assert response.json()["code"] == "already_seated"


async def test_only_the_host_changes_the_options(
    open_browser: OpenBrowser,
) -> None:
    host, player = open_browser(), open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    await _join(player, code, "Nico")
    path = f"{_ROOMS}/current/options"
    response = await player.put(path, json={"lives": 3, "ais": 0})
    assert response.json()["code"] == "not_host"
    response = await host.put(path, json={"lives": 3, "ais": 2})
    assert response.json()["code"] == "invalid_options"
    await host.put(path, json={"lives": 3, "ais": 0})
    lobby = await _fetch_lobby(player)
    assert lobby["options"] == {"lives": 3, "ais": 0}
    # Skip the interview without an AI.
    assert all(seat["is_ready"] for seat in lobby["seats"])


async def test_the_modes_and_ais_that_do_not_exist_yet_are_refused(
    open_browser: OpenBrowser,
) -> None:
    browser = open_browser()
    response = await _create(browser, mode="solo")
    assert response.json()["code"] == "invalid_options"
    response = await _create(browser, options={"lives": 1, "ais": 2})
    assert response.json()["code"] == "invalid_options"


async def test_leaving_passes_the_host_and_deletes_the_empty_room(
    open_browser: OpenBrowser,
) -> None:
    host, player = open_browser(), open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    await _join(player, code, "Nico")
    response = await host.delete(f"{_ROOMS}/current/seat")
    assert response.status_code == 204
    lobby = await _fetch_lobby(player)
    assert [seat["is_host"] for seat in lobby["seats"]] == [True]
    await player.delete(f"{_ROOMS}/current/seat")
    response = await _join(host, code, "Dani")
    assert response.json()["code"] == "room_not_found"


async def test_a_match_that_started_admits_nobody_else(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host = open_browser()
    created = (await _create(host)).json()
    await _start(app, created["lobby"]["code"])
    late = open_browser()
    response = await _join(late, created["invite_token"], "Nico")
    assert response.json()["code"] == "match_started"
    response = await _join(late, created["lobby"]["code"], "Nico")
    assert response.json()["code"] == "room_not_found"
    response = await host.get(f"{_ROOMS}/current")
    assert response.json()["code"] == "match_started"


async def test_guessing_codes_is_limited(open_browser: OpenBrowser) -> None:
    browser = open_browser()
    codes = [
        (await _join(browser, "0000", "Nico")).json()["code"] for _ in range(21)
    ]
    assert codes == ["room_not_found"] * 20 + ["too_many_attempts"]
    browser.headers["X-Real-IP"] = "203.0.113.9"
    response = await _join(browser, "0000", "Nico")
    assert response.json()["code"] == "room_not_found"


async def test_what_expired_does_not_exist_and_is_deleted_whole(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host = open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    await host.put(f"{_ROOMS}/current/interview", json=_ANSWERS)
    room_id = await _find_room_id(app, code)
    seat = (await app.state.sessions.list_seats(room_id))[0]
    await _query(
        app,
        "UPDATE live.rooms SET expires_at = now() - interval '1 minute'"
        " WHERE id = %s RETURNING id",
        room_id,
    )
    response = await host.get(f"{_ROOMS}/current")
    assert response.json()["code"] == "room_not_found"
    await app.state.rooms.delete_expired()
    assert not await app.state.sessions.list_seats(room_id)
    assert await app.state.sessions.read_interview(seat.id) is None
    # Forget the browser too, when its own time has passed.
    await _query(
        app,
        "UPDATE live.guests SET expires_at = now() WHERE id = %s RETURNING id",
        seat.guest_id,
    )
    response = await host.get(f"{_ROOMS}/current")
    assert response.json()["code"] == "no_session"


async def test_each_change_keeps_a_waiting_room_open(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host = open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    room_id = await _find_room_id(app, code)
    quiet = datetime.timedelta(minutes=14)

    async def has_extended(request: Awaitable[httpx.Response]) -> bool:
        """Tell whether a request starts to count the quiet time again.

        Args:
            request: The request.

        Returns:
            Whether it does.
        """
        await _query(
            app,
            "UPDATE live.rooms SET expires_at = now() + interval '5 minutes'"
            " WHERE id = %s RETURNING id",
            room_id,
        )
        assert (await request).status_code == 200
        left = await app.state.rooms.find_life_left(room_id)
        return bool(left > quiet)

    options = {"lives": 1, "ais": 1}
    assert await has_extended(_join(open_browser(), code, "Nico"))
    assert await has_extended(
        host.put(f"{_ROOMS}/current/options", json=options)
    )
    assert await has_extended(
        host.put(f"{_ROOMS}/current/interview", json=_ANSWERS)
    )
    assert not await has_extended(host.get(f"{_ROOMS}/current"))


async def test_the_cleaning_lets_a_live_room_close_first(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    code = (await _create(open_browser())).json()["lobby"]["code"]
    room_id = await _find_room_id(app, code)
    await _query(
        app,
        "UPDATE live.rooms SET expires_at = now() WHERE id = %s RETURNING id",
        room_id,
    )
    assert await app.state.rooms.find_life_left(room_id) is None
    # Never bring it back once its time has passed.
    await app.state.rooms.extend_life(room_id)
    assert await app.state.rooms.find(room_id) is None
    await app.state.rooms.delete_expired()
    assert await app.state.sessions.list_seats(room_id)


async def test_a_single_process_writes_in_a_room(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    code = (await _create(open_browser())).json()["lobby"]["code"]
    rooms = app.state.rooms
    room_id = await _find_room_id(app, code)
    old = await rooms.claim(room_id, uuid.uuid4(), _MINUTE)
    assert old.state is None
    assert await rooms.claim(room_id, uuid.uuid4(), _MINUTE) is None
    assert await rooms.renew(old.lease, -_MINUTE)
    new = await rooms.claim(room_id, uuid.uuid4(), _MINUTE)
    assert new.lease.epoch == old.lease.epoch + 1
    assert await rooms.save_state(new.lease, {"round": 2}, _MINUTE)
    assert not await rooms.save_state(old.lease, {"round": 1}, _MINUTE)
    assert not await rooms.renew(old.lease, _MINUTE)
    await rooms.release(old.lease)
    assert await rooms.claim(room_id, uuid.uuid4(), _MINUTE) is None
    await rooms.release(new.lease)
    last = await rooms.claim(room_id, uuid.uuid4(), _MINUTE)
    assert last.state == {"round": 2}


async def test_the_answers_are_saved_and_replaced(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host = open_browser()
    code = (await _create(host)).json()["lobby"]["code"]
    path = f"{_ROOMS}/current/interview"
    await host.put(path, json=_ANSWERS)
    answers = ["ñ 🙂", "b\0", "c", "d"]
    response = await host.put(path, json=_ANSWERS | {"answers": answers})
    assert response.status_code == 200
    seats = await app.state.sessions.list_seats(await _find_room_id(app, code))
    saved = await app.state.sessions.read_interview(seats[0].id)
    assert saved.answers == ("ñ 🙂", "b", "c", "d")


async def test_a_room_opens_again_after_a_match(
    app: fastapi.FastAPI, open_browser: OpenBrowser
) -> None:
    host = open_browser()
    room = (await _create(host)).json()
    room_id = await _start(app, room["lobby"]["code"])
    rooms = app.state.rooms
    row = await _query(
        app, "SELECT owner, epoch FROM live.rooms WHERE id = %s", room_id
    )
    lease = sessions.Lease(room_id, *row[0])
    assert await rooms.open_again(lease, "ZZZZ")
    found = await rooms.find(room_id)
    assert (found.status, found.code) == ("waiting", "ZZZZ")
    # Let nobody write with the old permission.
    assert not await rooms.save_state(lease, {}, _MINUTE)
    assert (await _fetch_lobby(host))["seats"][0]["is_host"]
