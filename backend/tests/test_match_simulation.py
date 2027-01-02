"""Play matches by chance and check what each player receives.

Set SIMULATED_MATCHES to play thousands of them after changing the rules:
  docker compose run --rm -e SIMULATED_MATCHES=5000 --entrypoint pytest \
    --workdir /repo/backend checks -q tests/test_match_simulation.py
"""

from collections.abc import Iterator
import dataclasses
import os
import random

from tests import match_tools

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import names
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import player_events
from src.transforms import player_view
from src.transforms import walking

_MATCHES = int(os.environ.get("SIMULATED_MATCHES", "48"))
# Play fewer matches where every event of every player is compared.
_COMPARED_MATCHES = max(_MATCHES // 4, 1)
_ZONES: tuple[names.Zone, ...] = (
    "laboratory",
    "kitchen",
    "engines",
    "storage",
    "hallway",
)


def _hide(
    chance: random.Random,
    match: match_state.Match,
    viewer: match_state.Participant,
) -> match_state.Match:
    """Change everything that a viewer must not know.

    Args:
        chance: Origin of the changes.
        match: State of the match.
        viewer: Who plays with a character and does not see everything.

    Returns:
        A state that must look the same to the viewer.
    """
    own = match_state.get_character(match, viewer.character)
    known_ais = match.found_ais if own.is_impostor else frozenset[str]()
    others = [
        c for c in match.characters if c.id != own.id and c.id not in known_ais
    ]
    # Let anybody else be the impostor, but keep whether there is one in play.
    votes = player_view.list_votes(match)
    suspects = [
        c.id
        for c in others
        if c.status == "in_play" or c.id in match.unannounced
    ]
    has_other_impostor = "impostor" in votes and not own.is_impostor
    impostor = chance.choice(suspects) if has_other_impostor else None
    changed = []
    for original in others:
        character = original
        is_hidden = character.id in match.unannounced or (
            character.status == "in_play" and character.zone != own.zone
        )
        if is_hidden:
            zone = chance.choice([z for z in _ZONES if z != own.zone])
            tile = (
                match_tools.HALLWAY
                if zone == "hallway"
                else match_tools.STOPS[zone]
            )
            character = dataclasses.replace(
                original, zone=zone, tile=tile, walk=None, status="in_play"
            )
        changed.append(
            dataclasses.replace(
                character,
                seat="other",
                lives=chance.randint(0, rules.MAX_LIVES),
                is_impostor=character.id == impostor,
                is_ai="ai" in votes and chance.random() < 0.5,
                replaced_round=chance.choice((None, 1)),
                has_person=chance.random() < 0.5,
                absent_since_ms=chance.choice((None, match.now_ms)),
                is_asking_for_help=not is_hidden
                and original.is_asking_for_help,
                repair_ends_at_ms=None
                if is_hidden
                else original.repair_ends_at_ms,
                repair_partner=None,
            )
        )
    match = match_state.replace_characters(match, changed)
    return dataclasses.replace(
        match,
        seed="other",
        ais_to_enter=int("ai" in votes),
        eliminations=chance.randint(0, 2),
        clue=match.clue if match.is_clue_open else "kitchen",
        # Keep only the topic of the viewer, and how many are different.
        topics=tuple(
            dataclasses.replace(
                topic,
                group=topic.group
                if not own.is_impostor or topic.group == topic.impostor
                else "other",
                impostor=topic.impostor if own.is_impostor else "other",
            )
            for topic in match.topics
        ),
        topic_records=(),
        lines=tuple(
            line
            if own.id in line.heard_by
            else dataclasses.replace(line, text="other", is_ai=not line.is_ai)
            for line in match.lines
        ),
        current=dataclasses.replace(
            match.current,
            company={},
            ballots={},
            named={
                who: named
                for who, named in match.current.named.items()
                if who == own.id
            },
            meeting_requests=frozenset(),
            has_acted=match.current.has_acted and own.is_impostor,
        ),
    )


def _check_secrets(chance: random.Random, match: match_state.Match) -> None:
    """Check that no view depends on what its player must not know.

    Args:
        chance: Origin of the changes.
        match: State of the match.
    """
    for viewer in match_tools.list_participants(match):
        if not player_view.can_see_all(match, viewer):
            view = player_view.build_view(match, viewer)
            other = player_view.build_view(_hide(chance, match, viewer), viewer)
            assert view == other


def _check_rules(match: match_state.Match) -> None:
    """Check what must be true in every moment.

    Args:
        match: State of the match.
    """
    assert 0 <= match.repairs <= match.limits.repairs_goal
    assert match.eliminations <= match.limits.max_eliminations
    assert match.round <= match.limits.rounds
    assert (
        sum(bool(c.replaced_round) for c in match.characters) <= rules.MAX_AIS
    )
    for character in match_state.list_in_play(match):
        tile = walking.locate(character, match.now_ms)
        assert walking.get_zone(tile) == character.zone


def test_nobody_learns_a_secret_and_every_match_ends() -> None:
    endings = set()
    for seed, players, ais in match_tools.list_matches(_MATCHES):
        chance = random.Random(f"secrets {seed}")
        for turn in match_tools.simulate(seed, players, ais):
            for state in turn.outcome.steps:
                _check_rules(state)
            if chance.random() < 0.05:
                _check_secrets(chance, turn.outcome.match)
        last = turn.outcome.match
        ended = player_events.build_snapshot(
            last, match_state.Participant(last.characters[0].id), 1, 1
        )[-1]
        assert isinstance(ended, events.MatchEnded)
        winners = tuple(e.role for e in ended.enemies if e.has_won)
        assert not (ended.crew_has_won and winners)
        endings.add((ended.crew_has_won, winners))
    assert {
        (True, ()),
        (False, ("impostor",)),
        (False, ("ai",)),
    } <= endings


def test_the_events_are_enough_to_know_the_view() -> None:
    for seed, players, ais in match_tools.list_matches(_COMPARED_MATCHES):
        browsers: dict[match_state.Participant, match_tools.Browser] = {}
        for turn in match_tools.simulate(seed, players, ais):
            for viewer in match_tools.list_participants(turn.before):
                is_expelled = (
                    viewer.is_ai
                    and not match_state.get_character(
                        turn.outcome.match, viewer.character
                    ).is_ai
                )
                if is_expelled:
                    continue
                if viewer not in browsers:
                    browsers[viewer] = match_tools.Browser()
                    for event in player_events.build_snapshot(
                        turn.before, viewer, 1, 1
                    ):
                        browsers[viewer].receive(event)
                sent = player_events.build_events(
                    turn.before, turn.outcome.steps, viewer, 1, 7
                )
                assert [e.n for e in sent] == list(range(7, 7 + len(sent)))
                for event in sent:
                    browsers[viewer].receive(event)
                match = turn.outcome.match
                assert browsers[viewer].build_view(
                    match.now_ms
                ) == player_view.build_view(match, viewer)


def _play_twins(
    seed: int, match: match_state.Match, victim: str
) -> Iterator[tuple[match_engine.Outcome, match_state.Match]]:
    """Play on until the next AI could enter, without discovering this one.

    Args:
        seed: Origin of the choices.
        match: State just after an AI entered, or its twin without it.
        victim: Character that was replaced.

    Yields:
        What happened, and the state before it.
    """
    chance = random.Random(seed)
    last_round = match.round + 1
    while True:
        now_ms = match.now_ms + chance.choice((300, 1_500, 4_000))
        if match.round == last_round and now_ms >= match.phase_ends_at_ms:
            return
        actor = chance.choice(match.characters).id
        # Choose from the same state in both twins: the choice only uses what
        # is public.
        action = match_tools.choose_action(
            chance, match, match_state.Participant(actor)
        )
        is_special = isinstance(
            action, actions.RequestMeeting | actions.Predict
        ) or victim in {
            getattr(action, "target", None),
            getattr(action, "ai", None),
        }
        if is_special:
            continue
        outcome = match_engine.apply(
            match, match_tools.get_controller(match, actor), action, now_ms
        )
        yield outcome, match
        match = outcome.match


def test_a_replacement_changes_nothing_for_the_others() -> None:
    compared = 0
    for seed in range(_COMPARED_MATCHES):
        players = 4 + seed % 5
        before = match_tools.create_match(players, 1, str(seed))
        real = match_tools.skip_to(before, "meeting")
        victim = next(c for c in real.characters if c.is_ai)
        # Undo the replacement, and nothing else.
        twin = dataclasses.replace(
            match_state.replace_characters(
                real,
                [dataclasses.replace(victim, is_ai=False, replaced_round=None)],
            ),
            ais_to_enter=1,
        )
        viewers = [
            match_state.Participant(c.id)
            for c in real.characters
            if c.id != victim.id
        ]
        for viewer in viewers:
            assert player_events.build_events(
                before, [real], viewer, 1, 1
            ) == player_events.build_events(before, [twin], viewer, 1, 1)
        for (one, one_before), (two, two_before) in zip(
            _play_twins(seed, real, victim.id),
            _play_twins(seed, twin, victim.id),
            strict=True,
        ):
            assert one.rejection == two.rejection
            for viewer in viewers:
                assert player_events.build_events(
                    one_before, one.steps, viewer, 1, 1
                ) == player_events.build_events(
                    two_before, two.steps, viewer, 1, 1
                )
                compared += 1
    assert compared > _COMPARED_MATCHES
