"""Test how the character of an AI walks and repairs."""

import random

from tests import match_tools

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import views
from src.services.rooms import habits as habits_lib
from src.services.rooms import walker as walkers
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import player_view
from src.transforms import walking

_CALM = habits_lib.Habits(rests_ms=(50_000,), moves=1, moves_to_stops=1)
_QUICK = habits_lib.Habits(
    rests_ms=(1_000, 1_500), moves=20, moves_to_stops=20, repairs=18
)


def _play_round(
    habits: habits_lib.Habits, seed: int
) -> list[actions.ClientAction]:
    """Walk a whole phase of the map.

    Args:
        habits: How the person plays.
        seed: Origin of the choices.

    Returns:
        What the character did.
    """
    match = match_tools.create_match(5, 1)
    own = next(c for c in match.characters if not c.is_impostor)
    participant = match_state.Participant(own.id)
    walker = walkers.Walker(habits, random.Random(seed))
    done: list[actions.ClientAction] = []
    now_ms = match.now_ms
    while True:
        now_ms += int(walker.choose_rest_s() * 1000)
        match = match_engine.advance(match, now_ms).match
        if match.phase != "map":
            return done
        step = walker.choose_step(player_view.build_view(match, participant))
        if step.action is None:
            continue
        outcome = match_engine.apply(match, participant, step.action, now_ms)
        # Never ask for what a page would not offer.
        assert outcome.rejection is None
        match = outcome.match
        done.append(step.action)
        now_ms += int(step.busy_s * 1000)


def test_the_steps_are_always_allowed_and_use_the_station() -> None:
    rounds = [_play_round(habits_lib.Habits(), seed) for seed in range(40)]
    moves = [a for r in rounds for a in r if isinstance(a, actions.Move)]
    assert {walking.get_zone(move.to) for move in moves} == {
        "laboratory",
        "kitchen",
        "engines",
        "storage",
        "hallway",
    }
    assert any(isinstance(a, actions.Repair) for r in rounds for a in r)


def test_it_moves_as_much_as_its_person_did() -> None:
    calm = sum(len(_play_round(_CALM, seed)) for seed in range(30))
    quick = sum(len(_play_round(_QUICK, seed)) for seed in range(30))
    assert quick > 2 * calm


def test_it_does_not_leave_in_the_middle_of_a_conversation() -> None:
    match = match_tools.create_match(5, 1)
    own, other = (c for c in match.characters[:2])
    match = match_tools.act(
        match, other.id, actions.Talk(id="a", text="hola"), 1_000
    )
    view = player_view.build_view(match, match_state.Participant(own.id))
    walker = walkers.Walker(_QUICK, random.Random(1))
    assert all(walker.choose_step(view).action is None for _ in range(20))
    later: views.PlayerView = view.model_copy(
        update={"now_ms": view.now_ms + 15_000}
    )
    assert any(walker.choose_step(later).action for _ in range(20))


def test_it_learns_the_rests_and_the_repairs_of_a_person() -> None:
    match = match_tools.create_match(5, 1)
    own = match.characters[0].id
    habits = habits_lib.Habits()
    go = actions.Move(id="a", to=match_tools.STOPS["kitchen"])
    match = match_tools.act(match, own, go, 3_000)
    habits = habits_lib.learn_action(habits, match, own, go)
    walk = match.characters[0].walk
    assert walk
    walk_ms = (len(walk.path) - 1) * walking.STEP_MS
    match = match_tools.act(match, own, actions.Repair(id="b"), walk_ms + 2_000)
    habits = habits_lib.learn_action(habits, match, own, actions.Repair(id="b"))
    assert habits.rests_ms == (3_000, 2_000)
    assert (habits.moves, habits.moves_to_stops, habits.repairs) == (1, 1, 1)
    match = match_tools.wait(match, rules.REPAIR_S * 1000 + 4_000)
    assert habits_lib.learn_ending(habits, match).rests_ms[-1] == 4_000


def test_it_helps_most_of_the_times_and_waits_until_the_end() -> None:
    match = match_tools.create_match(6, 1)
    own, other = (c.id for c in match.characters[:2])
    match = match_tools.send(match, {own: "kitchen", other: "kitchen"})
    viewer = match_state.Participant(own)
    alone = player_view.build_view(match, viewer)
    match = match_tools.act(match, other, actions.Repair(id="a"))
    asked = player_view.build_view(match, viewer)
    assert (walkers.is_invited(alone), walkers.is_invited(asked)) == (
        False,
        True,
    )
    walker = walkers.Walker(_QUICK, random.Random(1))
    accepted = sum(walker.is_willing_to_help(asked) for _ in range(100))
    assert 70 < accepted < 100
    match = match_tools.act(match, own, actions.Repair(id="a"))
    repairing = player_view.build_view(match, viewer)
    assert not walkers.is_invited(repairing)
    assert all(walker.choose_step(repairing).action is None for _ in range(30))
