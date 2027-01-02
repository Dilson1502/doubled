"""Test each rule of the match."""

import dataclasses
import json

import pytest
from tests import match_tools

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import views
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import player_events
from src.transforms import player_view

_SECOND = 1000


def _reject(
    match: match_state.Match,
    participant: match_state.Participant,
    action: actions.ClientAction,
) -> names.RejectionCode | None:
    """Do an action that the rules must reject.

    Args:
        match: State of the match.
        participant: Who asks.
        action: What they ask for.

    Returns:
        The reason.
    """
    outcome = match_engine.apply(match, participant, action, match.now_ms)
    assert outcome.match == match
    return outcome.rejection


def _find_ending(match: match_state.Match) -> events.MatchEnded:
    """Find the event that ends a match.

    Args:
        match: Last state.

    Returns:
        The event.
    """
    viewer = match_state.Participant(match.characters[0].id)
    event = player_events.build_snapshot(match, viewer, 1, 1)[-1]
    assert isinstance(event, events.MatchEnded)
    return event


def _leave_alone(
    match: match_state.Match,
) -> tuple[match_state.Match, match_state.Character, str]:
    """Leave the impostor alone with a victim in the kitchen.

    Args:
        match: State in the map.

    Returns:
        The new state, the impostor and the victim.
    """
    impostor = match_tools.get_impostor(match)
    victim = match_tools.list_crew(match)[0].id
    match = match_tools.send(match, {impostor.id: "kitchen", victim: "kitchen"})
    return match, impostor, victim


def test_the_phases_follow_each_other_until_the_last_round() -> None:
    match = match_tools.create_match(6, 0, lives=3)
    seen = []
    while match.phase != "reveal":
        start = match.now_ms
        seen.append((match.round, match.phase, match.phase_ends_at_ms - start))
        match = match_engine.advance(match, match.phase_ends_at_ms).match
    durations: tuple[tuple[names.Phase, int], ...] = (
        ("map", 75_000),
        ("topic", 20_000),
        ("meeting", 90_000),
        ("vote", 20_000),
        ("result", 15_000),
    )
    assert seen == [
        (round_, phase, duration)
        for round_ in (1, 2, 3)
        for phase, duration in durations
    ]
    assert match_engine.find_next_change(match) is None


def test_one_long_wait_is_the_same_as_many_short_ones() -> None:
    match = match_tools.create_match(5, 1)
    walker = match.characters[0].id
    match = match_tools.act(
        match,
        walker,
        actions.Move(id="a", to=match_tools.STOPS["kitchen"]),
    )
    slow = match
    for _ in range(900):
        slow = match_tools.wait(slow, 100)
    assert slow == match_tools.wait(match, 90_000)


def test_the_saved_state_is_the_same_after_reading_it() -> None:
    for turn in match_tools.simulate(3, 7, 1):
        match = turn.outcome.match
    text = json.dumps(match_state.write_match(match))
    assert match_state.read_match(json.loads(text)) == match


def test_a_pause_delays_everything() -> None:
    match = match_tools.create_match(5, 1)
    walker, other = match.characters[0], match.characters[1]
    match = match_tools.act(
        match,
        walker.id,
        actions.Move(id="a", to=match_tools.STOPS["engines"]),
    )
    match = match_engine.record_presence(
        match, other.seat, match.now_ms, match.now_ms
    ).match
    later = match_engine.add_pause(match, 5_000)
    assert match_engine.add_pause(
        match_tools.wait(match, 70_000), 5_000
    ) == match_tools.wait(later, 70_000)


def test_nobody_walks_to_a_wall_or_out_of_the_map() -> None:
    match = match_tools.create_match(5, 0)
    who = match_state.Participant(match.characters[0].id)
    for tile in (station.Tile(6, 0), station.Tile(99, -1)):
        assert (
            _reject(match, who, actions.Move(id="a", to=tile)) == "unreachable"
        )


def test_two_players_repair_a_room_once_per_round_without_moving() -> None:
    match = match_tools.create_match(6, 0)
    one, two, three = (c.id for c in match.characters[:3])
    match = match_tools.send(match, dict.fromkeys((one, two), "kitchen"))
    repair = actions.Repair(id="a")
    match = match_tools.act(match, one, repair)
    assert match_tools.wait(match, 20_000).repairs == 0
    match = match_tools.act(match, two, repair)
    for who in (one, two):
        moved = match_tools.act(
            match, who, actions.Move(id="a", to=station.Tile(12, 3)), 4_000
        )
        assert match_tools.wait(moved, 6_000).repairs == 0
    assert match_tools.wait(match, 4_999).repairs == 0
    match = match_tools.wait(match, 5_000)
    assert match.repairs == 1
    assert _reject(match, match_state.Participant(two), repair) == "not_allowed"
    match = match_tools.send(match, {three: "kitchen"})
    late = match_state.Participant(three)
    assert _reject(match, late, repair) == "not_allowed"


def test_a_third_player_cannot_join_a_pair() -> None:
    match = match_tools.create_match(6, 0)
    one, two, three = (c.id for c in match.characters[:3])
    match = match_tools.send(match, dict.fromkeys((one, two, three), "kitchen"))
    match = match_tools.repair_together(match, one, two)
    who = match_state.Participant(three)
    assert _reject(match, who, actions.Repair(id="a")) == "not_allowed"


def test_whoever_is_in_the_room_sees_the_repair_and_nobody_else() -> None:
    match = match_tools.create_match(6, 0)
    one, two, far = (c.id for c in match.characters[:3])
    match = match_tools.send(match, dict.fromkeys((one, two), "kitchen"))

    def show(character_id: str) -> views.RoomRepair | None:
        """Show the repair that a character sees.

        Args:
            character_id: The character.

        Returns:
            The repair.
        """
        viewer = match_state.Participant(character_id)
        return player_view.build_view(match, viewer).room_repair

    match = match_tools.act(match, one, actions.Repair(id="a"))
    asked = views.RoomRepair(characters=(one,), ends_at_ms=None)
    assert (show(two), show(far)) == (asked, None)
    match = match_tools.act(match, two, actions.Repair(id="a"))
    seen = show(one)
    assert seen and set(seen.characters) == {one, two}
    assert seen.ends_at_ms == match.now_ms + rules.REPAIR_S * _SECOND
    assert show(far) is None


def test_few_players_repair_alone_but_slower() -> None:
    match = match_tools.create_match(4, 0)
    one, two = match.characters[0].id, match.characters[1].id
    match = match_tools.send(match, dict.fromkeys((one, two), "kitchen"))
    match = match_tools.act(match, one, actions.Repair(id="a"))
    assert match_tools.wait(match, 9_999).repairs == 0
    assert match_tools.wait(match, 10_000).repairs == 1
    helped = match_tools.act(match, two, actions.Repair(id="a"), 1_000)
    assert match_tools.wait(helped, 5_000).repairs == 1
    late = match_tools.act(match, two, actions.Repair(id="a"), 8_000)
    assert match_tools.wait(late, 2_000).repairs == 1


def test_a_secret_elimination_does_not_show_in_the_repairs() -> None:
    match, impostor, victim = _leave_alone(
        match_tools.skip_to(match_tools.create_match(5, 0), "map")
    )
    match = match_tools.act(
        match, impostor.id, actions.Eliminate(id="a", target=victim)
    )
    match = match_tools.act(match, impostor.id, actions.Repair(id="a"))
    # Ask for help although four are left: nobody knows it until the meeting.
    own = match_state.get_character(match, impostor.id)
    assert (own.is_asking_for_help, own.repair_ends_at_ms) == (True, None)


def test_a_repair_protects_from_the_impostor() -> None:
    match, impostor, victim = _leave_alone(
        match_tools.skip_to(match_tools.create_match(6, 0), "map")
    )
    who = match_state.Participant(impostor.id)
    eliminate = actions.Eliminate(id="a", target=victim)
    asking = match_tools.act(match, victim, actions.Repair(id="a"))
    match_tools.act(asking, impostor.id, eliminate)
    match = match_tools.repair_together(match, victim, impostor.id)
    assert _reject(match, who, eliminate) == "not_allowed"
    assert _reject(match, who, actions.Sabotage(id="a")) == "not_allowed"
    match = match_tools.wait(match, 5_000)
    match_tools.act(match, impostor.id, eliminate)


def test_nobody_repairs_or_sabotages_the_hallway() -> None:
    match = match_tools.create_match(5, 0)
    who = match_state.Participant(match_tools.get_impostor(match).id)
    for action in (actions.Repair(id="a"), actions.Sabotage(id="a")):
        assert _reject(match, who, action) == "not_allowed"


def test_a_sabotage_undoes_a_repair_and_uses_the_action() -> None:
    match = match_tools.create_match(7, 0)
    impostor = match_tools.get_impostor(match).id
    crew = [c.id for c in match_tools.list_crew(match)]
    rooms: tuple[names.Room, ...] = ("kitchen", "engines", "storage")
    match = match_tools.send(
        match,
        dict(zip(crew, rooms * 2, strict=True)) | {impostor: "laboratory"},
    )
    for one, other in zip(crew[:3], crew[3:], strict=True):
        match = match_tools.repair_together(match, one, other)
    match = match_tools.wait(match, 5_000)
    before = match
    match = match_tools.act(match, impostor, actions.Sabotage(id="a"))
    assert (before.repairs, match.repairs) == (3, 2)
    for viewer in match_tools.list_participants(match):
        found = player_events.build_events(before, [match], viewer, 1, 1)
        assert isinstance(found[0], events.RepairsChanged)
        assert (found[0].cause, found[0].room) == ("sabotage", "laboratory")
    who = match_state.Participant(impostor)
    assert _reject(match, who, actions.Sabotage(id="a")) == "not_allowed"
    match = match_tools.skip_to(match, "map")
    assert player_view.build_view(match, who).own.can_act


def test_the_impostor_eliminates_from_the_second_round_and_alone() -> None:
    match, impostor, victim = _leave_alone(match_tools.create_match(5, 0))
    who = match_state.Participant(impostor.id)
    eliminate = actions.Eliminate(id="a", target=victim)
    assert _reject(match, who, eliminate) == "not_allowed"

    match, *_ = _leave_alone(match_tools.skip_to(match, "map"))
    witness = match_tools.list_crew(match)[1].id
    seen = match_tools.send(match, {witness: "kitchen"})
    assert _reject(seen, who, eliminate) == "not_allowed"
    assert (
        _reject(match, match_state.Participant(victim), eliminate)
        == "not_allowed"
    )

    match = match_tools.act(match, impostor.id, eliminate)
    other = match_state.Participant(witness)
    before = player_view.build_view(match, other)
    assert {c.status for c in before.characters} == {"in_play"}
    own = player_view.build_view(match, match_state.Participant(victim)).own
    assert (own.standing, own.impostor) == ("eliminated", impostor.id)

    match = match_tools.skip_to(match, "meeting")
    after = player_view.build_view(match, other)
    assert [c.id for c in after.characters if c.status == "eliminated"] == [
        victim
    ]


def test_the_impostor_has_a_limit_of_eliminations() -> None:
    match = match_tools.create_match(4, 0)
    for _ in range(2):
        match = match_tools.skip_to(match, "map")
        match, impostor, victim = _leave_alone(match)
        outcome = match_engine.apply(
            match,
            match_state.Participant(impostor.id),
            actions.Eliminate(id="a", target=victim),
            match.now_ms,
        )
        match = outcome.match
    assert outcome.rejection == "not_allowed"
    assert match.eliminations == 1


def test_an_ai_survives_and_only_the_impostor_learns_it() -> None:
    match = match_tools.create_match(5, 1)
    impostor = match_tools.get_impostor(match).id
    match = match_tools.skip_to(match, "map")
    ai = next(c.id for c in match.characters if c.is_ai)
    match = match_tools.send(match, {impostor: "kitchen", ai: "kitchen"})
    before = match
    match = match_tools.act(
        match, impostor, actions.Eliminate(id="a", target=ai)
    )
    own = player_view.build_view(match, match_state.Participant(impostor)).own
    assert (own.ais, own.can_act) == ((ai,), False)
    for viewer in match_tools.list_participants(match):
        if viewer.character != impostor:
            assert not player_events.build_events(before, [match], viewer, 1, 1)


def test_the_ai_takes_the_loneliest_and_never_the_impostor() -> None:
    for seed in range(20):
        match = match_tools.create_match(6, 1, str(seed))
        impostor = match_tools.get_impostor(match).id
        lonely, other = (c.id for c in match_tools.list_crew(match)[:2])
        match = match_tools.send(match, {impostor: "engines"})
        match = match_tools.send(match, {lonely: "kitchen"})
        match = match_tools.send(match, {other: "storage"})
        match = match_tools.skip_to(match, "meeting")
        assert [c.id for c in match.characters if c.is_ai] == [lonely]
        assert match.clue == "kitchen"


def test_the_ai_takes_somebody_even_if_nobody_was_alone() -> None:
    match = match_tools.skip_to(match_tools.create_match(5, 1), "meeting")
    assert [c.is_impostor for c in match.characters if c.is_ai] == [False]


def test_the_ai_leaves_alone_whoever_lost_the_connection() -> None:
    match = match_tools.create_match(6, 1)
    lonely = match_tools.list_crew(match)[0]
    match = match_tools.send(match, {lonely.id: "kitchen"})
    match = match_tools.wait(match, 50_000)
    match = match_engine.record_presence(
        match, lonely.seat, match.now_ms, match.now_ms
    ).match
    match = match_tools.skip_to(match, "meeting")
    ais = [c.id for c in match.characters if c.is_ai]
    assert ais
    assert ais != [lonely.id]


def test_only_who_controls_a_character_acts_with_it() -> None:
    match = match_tools.skip_to(match_tools.create_match(5, 1), "meeting")
    ai = next(c.id for c in match.characters if c.is_ai)
    person = match_state.Participant(ai)
    talk = actions.Talk(id="a", text="hello")
    assert _reject(match, person, talk) == "not_allowed"
    match = match_tools.skip_to(match, "vote")
    match = match_tools.vote(
        match, [c.id for c in match_tools.list_crew(match)], ai=ai
    )
    match = match_tools.skip_to(match, "meeting")
    late = match_state.Participant(ai, is_ai=True)
    assert _reject(match, late, talk) == "not_allowed"
    assert match_tools.act(match, ai, talk).lines[-1].character == ai


def test_the_same_zone_hears_an_encounter_and_everybody_a_meeting() -> None:
    match = match_tools.create_match(5, 0)
    one, two, three = (c.id for c in match.characters[:3])
    match = match_tools.send(match, {one: "kitchen", two: "kitchen"})
    match = match_tools.act(match, one, actions.Talk(id="a", text="secret"))

    def read(character_id: str) -> list[str]:
        """Read the chat of a character.

        Args:
            character_id: The character.

        Returns:
            Its texts.
        """
        viewer = match_state.Participant(character_id)
        return [
            line.text for line in player_view.build_view(match, viewer).chat
        ]

    assert (read(two), read(three)) == (["secret"], [])
    match = match_tools.skip_to(match, "meeting")
    match = match_tools.act(match, one, actions.Talk(id="a", text="public"))
    assert (read(two), read(three)) == (["secret", "public"], ["public"])


def test_an_encounter_ends_until_somebody_comes_or_goes() -> None:
    match = match_tools.create_match(5, 0)
    one, two, three = (c.id for c in match.characters[:3])
    talk = actions.Talk(id="a", text="hello")
    match = match_tools.send(match, {one: "kitchen"})
    who = match_state.Participant(one)
    assert _reject(match, who, talk) == "not_allowed"
    match = match_tools.send(match, {two: "kitchen"})
    match = match_tools.act(match, one, talk)
    match = match_tools.act(match, two, talk, 29_999)
    match = match_tools.wait(match, 1)
    assert _reject(match, who, talk) == "not_allowed"
    match = match_tools.send(match, {three: "kitchen"})
    match_tools.act(match, one, talk)


def test_half_of_the_players_bring_the_meeting_forward() -> None:
    match = match_tools.create_match(5, 0)
    ask = actions.RequestMeeting(id="a")
    ids = [c.id for c in match.characters]
    match = match_tools.send(match, {ids[0]: "kitchen"})
    who = match_state.Participant(ids[0])
    assert _reject(match, who, ask) == "not_allowed"
    for character_id in (ids[1], ids[1], ids[2]):
        match = match_tools.act(match, character_id, ask)
    assert match.phase == "map"
    match = match_tools.act(match, ids[3], ask)
    assert (match.phase, match.round) == ("topic", 1)


def test_a_wrong_accusation_only_costs_a_life_to_its_voters() -> None:
    match = match_tools.create_match(5, 0, lives=2)
    match = match_tools.skip_to(match, "vote")
    innocent, *others = (c.id for c in match_tools.list_crew(match))
    match = match_tools.vote(match, others, impostor=innocent)
    match = match_tools.skip_to(match, "result")
    result = match.current.result
    assert result
    assert result.impostor == match_state.Count(
        {innocent: 3}, 2, innocent, False
    )
    assert result.ai is None
    assert all(c.status == "in_play" for c in match.characters)
    assert {c.id for c in match.characters if c.lives == 1} == set(others)


def test_the_right_name_with_the_wrong_label_is_a_mistake() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 1), "vote")
    impostor = match_tools.get_impostor(match).id
    voters = [c.id for c in match_tools.list_crew(match)]
    match = match_tools.vote(match, voters, ai=impostor)
    match = match_tools.skip_to(match, "result")
    assert match.current.result
    assert match.current.result.ai
    assert match.current.result.ai.is_right is False
    assert match_state.has_impostor(match)


@pytest.mark.parametrize(
    ("first", "second", "is_accused"),
    [(3, 0, True), (2, 0, False), (3, 3, False), (3, 2, True)],
)
def test_an_accusation_needs_half_and_no_tie(
    first: int, second: int, is_accused: bool
) -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 0), "vote")
    ids = [c.id for c in match.characters]
    match = match_tools.vote(match, ids[1 : 1 + first], impostor=ids[0])
    voters = [ids[0], *ids[1 + first :]][:second]
    match = match_tools.vote(
        match, [v for v in voters if v != ids[1]], impostor=ids[1]
    )
    match = match_tools.skip_to(match, "result")
    assert match.current.result
    assert match.current.result.impostor
    accused = match.current.result.impostor.accused
    assert accused == (ids[0] if is_accused else None)


def test_invalid_votes_are_rejected() -> None:
    match = match_tools.skip_to(match_tools.create_match(4, 1), "vote")
    one, two, *_ = (c.id for c in match_tools.list_crew(match))
    who = match_state.Participant(one)
    for impostor, ai in ((None, one), (None, "other"), (two, None)):
        ballot = actions.Vote(id="a", impostor=impostor, ai=ai)
        assert _reject(match, who, ballot) == "not_allowed"
    match = match_tools.skip_to(match_tools.create_match(5, 1), "vote")
    who = match_state.Participant(match_tools.get_impostor(match).id)
    target = match_tools.list_crew(match)[0].id
    ballot = actions.Vote(id="a", impostor=target, ai=target)
    assert _reject(match, who, ballot) == "not_allowed"


def test_without_lives_nobody_votes_but_they_keep_playing() -> None:
    match = match_tools.skip_to(match_tools.create_match(5, 0), "vote")
    innocent, *others = (c.id for c in match_tools.list_crew(match))
    match = match_tools.vote(match, others, impostor=innocent)
    match = match_tools.skip_to(match, "meeting")
    match = match_tools.act(match, others[0], actions.Talk(id="a", text="hi"))
    match = match_tools.skip_to(match, "vote")
    who = match_state.Participant(others[0])
    ballot = actions.Vote(id="a", impostor=innocent, ai=None)
    assert _reject(match, who, ballot) == "not_allowed"
    own = player_view.build_view(match, who).own
    assert (own.standing, own.lives, own.can_vote) == ("playing", 0, False)


def test_an_expelled_ai_gives_the_character_back_with_a_life() -> None:
    match = match_tools.create_match(6, 1, lives=1)
    match = match_tools.skip_to(match, "vote")
    ai = next(c.id for c in match.characters if c.is_ai)
    crew = [c.id for c in match_tools.list_crew(match)]
    # Let the AI lose its last life in the same vote that finds it.
    impostor = match_tools.get_impostor(match).id
    match = match_tools.vote(match, crew[1:], impostor=crew[0], ai=ai)
    match = match_tools.vote(match, [ai], impostor=crew[0])
    match = match_tools.skip_to(match, "result")
    character = match_state.get_character(match, ai)
    assert (character.is_ai, character.lives) == (False, 1)
    own = player_view.build_view(match, match_state.Participant(ai)).own
    assert (own.standing, own.can_vote, own.ais) == ("playing", True, ())
    who = match_state.Participant(impostor)
    assert player_view.build_view(match, who).votes == ("impostor",)


def test_the_crew_wins_when_it_expels_every_enemy() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 1), "vote")
    ai = next(c.id for c in match.characters if c.is_ai)
    impostor = match_tools.get_impostor(match).id
    crew = [c.id for c in match_tools.list_crew(match)]
    match = match_tools.act(
        match_tools.skip_to(match, "meeting"),
        ai,
        actions.Talk(id="a", text="I am real"),
    )
    match = match_tools.skip_to(match, "vote")
    match = match_tools.vote(match, crew, impostor=impostor, ai=ai)
    match = match_tools.skip_to(match, "reveal")
    ending = _find_ending(match)
    assert ending.crew_has_won
    enemies = {enemy.role: enemy for enemy in ending.enemies}
    assert not enemies["ai"].has_won
    assert not enemies["impostor"].has_won
    assert enemies["ai"].replaced_round == 1
    assert enemies["ai"].expelled_round == 2
    assert enemies["impostor"].replaced_round is None
    assert enemies["impostor"].expelled_round == 2
    assert [line.text for line in enemies["ai"].lines] == ["I am real"]


def test_each_enemy_wins_alone() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 1), "vote")
    ai = next(c.id for c in match.characters if c.is_ai)
    crew = [c.id for c in match_tools.list_crew(match)]
    match = match_tools.vote(match, crew, ai=ai)
    ending = _find_ending(match_tools.skip_to(match, "reveal"))
    assert not ending.crew_has_won
    assert {e.role: e.has_won for e in ending.enemies} == {
        "impostor": True,
        "ai": False,
    }


def test_the_match_ends_when_no_crew_member_can_vote() -> None:
    match = match_tools.skip_to(match_tools.create_match(4, 0), "vote")
    impostor = match_tools.get_impostor(match).id
    one, two, three = (c.id for c in match_tools.list_crew(match))
    match = match_tools.vote(match, [two, three, impostor], impostor=one)
    match = match_tools.skip_to(match, "vote")
    match = match_tools.wait(match, rules.VOTE_S * _SECOND)
    # Leave the only one who can still vote.
    seat = match_state.get_character(match, one).seat
    match = match_engine.remove_person(match, seat, match.now_ms).match
    assert (match.phase, match.round) == ("reveal", 2)
    assert _find_ending(match).enemies[0].has_won


def test_an_absent_player_can_come_back_for_a_minute() -> None:
    match = match_tools.create_match(6, 0, lives=2)
    absent = match_tools.list_crew(match)[0]
    before = match
    outcome = match_engine.record_presence(
        match, absent.seat, match.now_ms, match.now_ms
    )
    other = match_state.Participant(match_tools.list_crew(match)[1].id)
    assert not player_events.build_events(before, outcome.steps, other, 1, 1)
    match = match_tools.wait(outcome.match, 59_999)
    back = match_engine.record_presence(
        match, absent.seat, None, match.now_ms
    ).match
    back = match_tools.wait(back, 60_000)
    assert match_state.get_character(back, absent.id).status == "in_play"
    gone = match_state.get_character(match_tools.wait(match, 1), absent.id)
    assert (gone.status, gone.lives) == ("gone", 2)


def test_nobody_notices_that_a_replaced_person_leaves() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 1), "meeting")
    ai = next(c for c in match.characters if c.is_ai)
    outcome = match_engine.remove_person(match, ai.seat, match.now_ms)
    for viewer in match_tools.list_participants(match):
        if viewer != match_state.Participant(ai.id):
            assert not player_events.build_events(
                match, outcome.steps, viewer, 1, 1
            )
    match = match_tools.skip_to(outcome.match, "vote")
    crew = [c.id for c in match_tools.list_crew(match)]
    match = match_tools.vote(match, crew, ai=ai.id)
    match = match_tools.skip_to(match, "result")
    assert match_state.get_character(match, ai.id).status == "expelled"


def test_nobody_wins_when_the_only_enemy_leaves() -> None:
    match = match_tools.create_match(5, 0)
    seat = match_tools.get_impostor(match).seat
    match = match_engine.remove_person(match, seat, match.now_ms).match
    ending = _find_ending(match)
    assert not ending.crew_has_won
    assert not ending.enemies[0].has_won


def test_the_match_goes_on_against_the_ai_without_the_impostor() -> None:
    match = match_tools.skip_to(match_tools.create_match(5, 1), "meeting")
    seat = match_tools.get_impostor(match).seat
    match = match_engine.remove_person(match, seat, match.now_ms).match
    assert player_view.list_votes(match) == ("ai",)
    match = match_tools.skip_to(match, "vote")
    ai = next(c.id for c in match.characters if c.is_ai)
    crew = [c.id for c in match_tools.list_crew(match)]
    match = match_tools.vote(match, crew, ai=ai)
    assert _find_ending(match_tools.skip_to(match, "reveal")).crew_has_won


def test_only_who_is_not_playing_predicts() -> None:
    match = match_tools.skip_to(match_tools.create_match(5, 1), "meeting")
    ai = next(c.id for c in match.characters if c.is_ai)
    crew = match_tools.list_crew(match)[0].id
    guess = actions.Predict(id="a", accused=crew)
    person = match_state.Participant(ai)
    assert (
        match_engine.apply(match, person, guess, match.now_ms).rejection is None
    )
    for participant in (
        match_state.Participant(crew),
        match_state.Participant(ai, is_ai=True),
    ):
        assert _reject(match, participant, guess) == "not_allowed"


def test_the_clue_of_a_match_without_ai_waits_for_the_meeting() -> None:
    match = match_tools.create_match(6, 0, lives=3)
    crew = [c.id for c in match_tools.list_crew(match)]
    goal = match.limits.repairs_goal
    match = dataclasses.replace(match, repairs=goal - 1)
    match = match_tools.skip_to(match, "map")
    match = match_tools.send(match, dict.fromkeys(crew[:2], "storage"))
    match = match_tools.repair_together(match, crew[0], crew[1])
    match = match_tools.send(
        match_tools.wait(match, 5_000), {crew[1]: "kitchen"}
    )
    viewer = match_state.Participant(crew[4])
    assert match.repairs == goal
    assert player_view.build_view(match, viewer).clue is None
    impostor = match_tools.get_impostor(match).id
    match = match_tools.send(match, {impostor: "kitchen"})
    match = match_tools.act(
        match, impostor, actions.Eliminate(id="a", target=crew[1])
    )
    assert player_view.build_view(match, viewer).clue is None
    match = match_tools.skip_to(match, "meeting")
    assert player_view.build_view(match, viewer).clue == "kitchen"


def test_two_characters_who_cross_a_door_together_see_each_other() -> None:
    match = match_tools.create_match(5, 0)
    one, two = match.characters[1], match.characters[2]
    match = match_tools.act(match, two.id, actions.Move(id="a", to=one.tile))
    match = match_tools.wait(match, 1_000)
    kitchen = match_tools.STOPS["kitchen"]
    for who in (one.id, two.id):
        match = match_tools.act(match, who, actions.Move(id="a", to=kitchen))
    found = player_events.build_events(
        match,
        match_engine.advance(match, match.now_ms + 10_000).steps,
        match_state.Participant(one.id),
        1,
        1,
    )
    walks = [
        event.path
        for event in found
        if isinstance(event, events.CharacterWalked)
        and event.character == two.id
    ]
    assert walks
    assert walks[-1][-1] == kitchen


def test_two_last_repairs_at_the_same_time_stop_at_the_goal() -> None:
    match = match_tools.create_match(5, 0)
    one, two, three, four = (c.id for c in match.characters[:4])
    places: dict[str, names.Room] = {
        one: "kitchen",
        two: "kitchen",
        three: "storage",
        four: "storage",
    }
    goal = match.limits.repairs_goal
    match = dataclasses.replace(
        match_tools.send(match, places), repairs=goal - 1
    )
    match = match_tools.repair_together(match, one, two)
    match = match_tools.repair_together(match, three, four)
    match = match_tools.wait(match, 5_000)
    assert match.repairs == goal
    assert match.current.repaired == {"kitchen", "storage"}
