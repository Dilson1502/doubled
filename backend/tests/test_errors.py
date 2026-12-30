"""Test how the failures are answered, without a database."""

from fastapi import testclient
import pytest

_ROOMS = "/api/v1/rooms"


def test_a_wrong_body_is_refused_without_repeating_it(
    client: testclient.TestClient,
) -> None:
    response = client.post(f"{_ROOMS}/join", json={"name": "Secret name"})
    assert response.status_code == 422
    assert response.json() == {"code": "invalid_request", "quota": None}


def test_an_unknown_address_answers_a_problem(
    client: testclient.TestClient,
) -> None:
    response = client.get("/api/v1/nothing")
    assert response.status_code == 404
    assert response.json()["code"] == "invalid_request"


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "current"), ("DELETE", "current/seat")],
)
def test_a_browser_without_a_cookie_has_no_session(
    client: testclient.TestClient, method: str, path: str
) -> None:
    response = client.request(method, f"{_ROOMS}/{path}")
    assert response.status_code == 401
    assert response.json()["code"] == "no_session"


def test_a_database_that_does_not_answer_is_a_problem(
    client: testclient.TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    body = {"name": "Nico", "language": "es", "key": "K7QX"}
    response = client.post(f"{_ROOMS}/join", json=body)
    assert response.status_code == 503
    assert response.json()["code"] == "unavailable"
    assert "Nico" not in caplog.text
