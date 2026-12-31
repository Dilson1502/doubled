"""Test the HTTP routes."""

import dataclasses

import fastapi
from fastapi import testclient
import pytest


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


@pytest.mark.parametrize("may_train", [False, True])
def test_players_can_know_who_receives_the_texts(
    client: testclient.TestClient, may_train: bool
) -> None:
    app = client.app
    assert isinstance(app, fastapi.FastAPI)
    found = app.state.settings
    llm = dataclasses.replace(found.llm, allows_training=may_train)
    app.state.settings = dataclasses.replace(found, llm=llm)
    body = client.get("/api/v1/model-provider").json()
    # Compare it whole: the key and the address must never go out.
    assert body == {
        "name": "simulated",
        "model": "none",
        "may_train": may_train,
    }
