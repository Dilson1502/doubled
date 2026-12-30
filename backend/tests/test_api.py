"""Test the HTTP routes."""

from fastapi import testclient


def test_health_answers_without_a_database(
    client: testclient.TestClient,
) -> None:
    response = client.get("/api/v1/health")
    assert response.json() == {"status": "ok"}


def test_station_is_served_whole(client: testclient.TestClient) -> None:
    body = client.get("/api/v1/station").json()
    assert (body["width"], body["height"]) == (17, 17)
    assert body["zones"][3][3] == "laboratory"
    assert body["zones"][0][6] is None
    assert set(body["stops"]) == {"laboratory", "kitchen", "engines", "storage"}
