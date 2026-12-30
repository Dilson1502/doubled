"""Test the messages between the browser and the server."""

import pydantic
import pytest

from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import http
from src.io.schemas import station
from src.io.schemas import views

_ACTIONS: pydantic.TypeAdapter[actions.ClientAction] = pydantic.TypeAdapter(
    actions.ClientAction
)
_EVENTS: pydantic.TypeAdapter[events.ServerEvent] = pydantic.TypeAdapter(
    events.ServerEvent
)


def test_an_action_is_read_by_its_type() -> None:
    action = _ACTIONS.validate_json(
        '{"v": 1, "id": "a", "type": "move", "to": {"x": 3, "y": 4}}'
    )
    assert action == actions.Move(id="a", to=station.Tile(3, 4))


@pytest.mark.parametrize(
    "text",
    [
        '{"v": 1, "id": "a", "type": "fly"}',
        '{"v": 2, "id": "a", "type": "repair"}',
        '{"v": 1, "id": "", "type": "repair"}',
        '{"v": 1, "id": "a", "type": "repair", "role": "impostor"}',
        '{"v": 1, "id": "a", "type": "talk", "text": "   "}',
        '{"v": 1, "id": "a", "type": "talk", "text": "' + "x" * 201 + '"}',
    ],
)
def test_wrong_actions_are_rejected(text: str) -> None:
    with pytest.raises(pydantic.ValidationError):
        _ACTIONS.validate_json(text)


def test_an_event_keeps_its_content_after_a_trip() -> None:
    event = events.CharacterVanished(gen=1, n=7, character="c1")
    assert _EVENTS.validate_json(event.model_dump_json()) == event


def test_the_interview_needs_every_answer_and_the_notice() -> None:
    answers = ["a", "b", "c", "d"]
    http.InterviewRequest.model_validate({
        "answers": answers,
        "accepts_notice": True,
    })
    for wrong in (
        {"answers": answers[:3], "accepts_notice": True},
        {"answers": answers, "accepts_notice": False},
    ):
        with pytest.raises(pydantic.ValidationError):
            http.InterviewRequest.model_validate(wrong)


@pytest.mark.parametrize(("lives", "ais"), [(0, 1), (4, 1), (2, -1), (2, 3)])
def test_options_out_of_range_are_rejected(lives: int, ais: int) -> None:
    with pytest.raises(pydantic.ValidationError):
        views.RoomOptions(lives=lives, ais=ais)


def test_the_end_tells_when_each_enemy_came_and_left() -> None:
    enemy = events.RevealedEnemy(
        character="c1",
        role="ai",
        has_won=False,
        replaced_round=1,
        expelled_round=2,
        lines=(),
    )
    event = events.MatchEnded(gen=1, n=9, crew_has_won=True, enemies=(enemy,))
    assert _EVENTS.validate_json(event.model_dump_json()) == event


@pytest.mark.parametrize("ends_at_ms", [None, 1_000])
def test_the_clock_of_a_conversation_can_be_forgotten(
    ends_at_ms: int | None,
) -> None:
    event = events.EncounterChanged(gen=1, n=2, ends_at_ms=ends_at_ms)
    assert _EVENTS.validate_json(event.model_dump_json()) == event
