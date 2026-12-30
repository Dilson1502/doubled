"""Test the WebSocket, with a real Postgres if there is one."""

from collections.abc import Callable
import os
from typing import Any

import fastapi
from fastapi import testclient
import httpx
import pytest
from tests import conftest

from src.api import rooms
from src.services.rooms import connection as connections

_PLAY = "/api/v1/play"
_ROOMS = "/api/v1/rooms"
_ANSWERS = {"answers": ["a", "b", "c", "d"], "accepts_notice": True}
_OPTIONS = {"lives": 1, "ais": 1}


@pytest.fixture(name="create_app")
def _create_app() -> Callable[[], fastapi.FastAPI]:
    """Prepare servers that share the real database.

    Returns:
        A function that starts a server.
    """
    url = os.environ.get("DATABASE_URL")
    if url is None:
        pytest.skip("there is no database")
    return lambda: conftest.create_app(url)


def test_a_browser_without_a_seat_is_sent_to_the_start(
    client: testclient.TestClient,
) -> None:
    with client.websocket_connect(_PLAY) as socket:
        assert socket.receive()["code"] == connections.NO_SEAT


@pytest.mark.parametrize(
    ("origin", "is_welcome"),
    [
        ("https://testserver", True),
        ("https://testserver:8180", True),
        ("https://evil.example", False),
        ("null", False),
    ],
)
def test_another_page_cannot_open_the_connection(
    client: testclient.TestClient, origin: str, is_welcome: bool
) -> None:
    headers = {"origin": origin}
    if is_welcome:
        with client.websocket_connect(_PLAY, headers=headers) as socket:
            assert socket.receive()["code"] == connections.NO_SEAT
        return
    with (
        pytest.raises(fastapi.WebSocketDisconnect),
        client.websocket_connect(_PLAY, headers=headers),
    ):
        pass


def _request(
    client: testclient.TestClient,
    method: str,
    path: str,
    cookie: str | None = None,
    body: dict[str, Any] | None = None,
) -> httpx.Response:
    """Send a request as a player.

    Args:
        client: Browser.
        method: Method of the request.
        path: Path after the one of the rooms.
        cookie: Secret of the browser.
        body: Content of the request.

    Returns:
        The answer.
    """
    client.cookies.clear()
    headers = {"cookie": f"{rooms.COOKIE}={cookie}"} if cookie else {}
    response: httpx.Response = client.request(
        method, f"{_ROOMS}{path}", json=body, headers=headers
    )
    return response


def _fill(client: testclient.TestClient) -> list[str]:
    """Create a room with players who are ready.

    Args:
        client: Browser.

    Returns:
        The secret of each one. The first one is the host.
    """
    cookies = []
    code = ""
    for i in range(4):
        body: dict[str, Any] = {"name": f"P{i}", "language": "es"}
        if i:
            response = _request(
                client, "POST", "/join", body={**body, "key": code}
            )
        else:
            response = _request(
                client,
                "POST",
                "",
                body={**body, "mode": "group", "options": _OPTIONS},
            )
            code = response.json()["lobby"]["code"]
        cookies.append(response.cookies[rooms.COOKIE])
        _request(client, "PUT", "/current/interview", cookies[-1], _ANSWERS)
    return cookies


def test_a_match_starts_and_another_server_continues_it(
    create_app: Callable[[], fastapi.FastAPI],
) -> None:
    site = "https://testserver"
    with testclient.TestClient(create_app(), base_url=site) as client:
        cookies = _fill(client)
        headers = [{"cookie": f"{rooms.COOKIE}={c}"} for c in cookies]
        with client.websocket_connect(_PLAY, headers=headers[1]) as socket:
            assert socket.receive_json()["type"] == "lobby"
            answer = _request(client, "POST", "/current/start", cookies[1])
            assert answer.json()["code"] == "not_host"
            answer = _request(client, "POST", "/current/start", cookies[0])
            assert answer.status_code == 204
            view = socket.receive_json()
            assert view["type"] == "view"
            socket.send_json({
                "v": 1,
                "id": "1",
                "type": "move",
                "to": {"x": 3, "y": 3},
            })
            assert socket.receive_json()["type"] == "walked"
    with testclient.TestClient(create_app(), base_url=site) as client:
        with client.websocket_connect(_PLAY, headers=headers[1]) as socket:
            again = socket.receive_json()
            assert again["type"] == "view"
            assert again["gen"] > view["gen"]
            assert again["view"]["own"] == view["view"]["own"]
        for cookie in cookies:
            answer = _request(client, "DELETE", "/current/seat", cookie)
            assert answer.status_code == 204
