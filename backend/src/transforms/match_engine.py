"""Run a match: create it, apply the actions and let the time pass.

Every function takes a state and returns another one, without a clock or a
network. Whoever calls gives the time, in milliseconds since 1970.
"""

from collections.abc import Collection
from collections.abc import Sequence
import dataclasses
import random
from typing import Final

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import names
from src.transforms import decisions
from src.transforms import match_state
from src.transforms import phases
from src.transforms import topics
from src.transforms import walking

_MS: Final = 1000
_ID_BITS: Final = 32


@dataclasses.dataclass(frozen=True)
class Player:
    """Hold who takes a seat in a new match.

    Attributes:
        seat: Identifier of the seat. It never leaves the server.
        name: Name.
        color: Color.
    """

    seat: str
    name: str = dataclasses.field(repr=False)
    color: names.Color


@dataclasses.dataclass(frozen=True)
class Outcome:
    """Hold what happened after an action or after some time.

    Attributes:
        match: The last state.
        steps: Every state that the match went through, in order, up to the
            last one. The events of each player come from comparing them.
        rejection: Why the action did nothing, if so. Time passes anyway.
    """

    match: match_state.Match
    steps: tuple[match_state.Match, ...]
    rejection: names.RejectionCode | None = None


def create_match(
    players: Sequence[Player],
    lives: int,
    ais: int,
    seed: str,
    now_ms: int,
    used_topics: Collection[str] = (),
) -> match_state.Match:
    """Deal the roles and start the first round.

    Args:
        players: Who plays, in the order of the seats.
        lives: Lives of each player.
        ais: AIs that will replace somebody.
        seed: Origin of every random choice. Use a new secret of at least 128
            bits: whoever knows it knows the roles.
        now_ms: Current time.
        used_topics: Topics that these players had in other matches.

    Returns:
        The first state.

    Raises:
        ValueError: If that many players cannot play with that many AIs.
    """
    limits = rules.get_match_rules(len(players), ais)
    ids = [
        f"{number:08x}"
        for number in random.Random(f"{seed}:ids").sample(
            range(2**_ID_BITS), len(players)
        )
    ]
    impostor = (
        random.Random(f"{seed}:roles").choice(ids)
        if limits.has_impostor
        else None
    )
    characters = []
    for position, player in enumerate(players):
        tile = phases.get_meeting_tile(position)
        characters.append(
            match_state.Character(
                id=ids[position],
                seat=player.seat,
                name=player.name,
                color=player.color,
                is_impostor=ids[position] == impostor,
                lives=lives,
                tile=tile,
                zone=walking.get_zone(tile),
            )
        )
    return match_state.Match(
        seed=seed,
        limits=limits,
        now_ms=now_ms,
        round=1,
        phase="map",
        phase_ends_at_ms=now_ms + rules.MAP_S * _MS,
        characters=tuple(characters),
        ais_to_enter=ais,
        topics=topics.choose_topics(limits, seed, used_topics),
    )


def _find_absence_end(character: match_state.Character) -> int | None:
    """Find when somebody without connection leaves the match.

    Args:
        character: The character of that person.

    Returns:
        The time, or nothing when they are connected or have already left.
    """
    if character.absent_since_ms is None or not character.has_person:
        return None
    return character.absent_since_ms + rules.ABSENCE_LIMIT_S * _MS


def find_next_change(match: match_state.Match) -> int | None:
    """Find when something will happen if nobody does anything.

    Args:
        match: State of the match.

    Returns:
        The time to call `advance`, or nothing when the match has ended.
    """
    if match.phase == "reveal":
        return None
    times: list[int | None] = [match.phase_ends_at_ms]
    for character in match_state.list_in_play(match):
        times += [
            walking.find_crossing(character, match.now_ms),
            character.repair_ends_at_ms,
            _find_absence_end(character),
        ]
    return max(min(time for time in times if time is not None), match.now_ms)


def _measure_company(
    match: match_state.Match, duration_ms: int
) -> dict[str, match_state.Company]:
    """Add some time to how accompanied each character has been.

    Args:
        match: State during that time, when nobody changes of zone.
        duration_ms: The time.

    Returns:
        The new measures.
    """
    measures = dict(match.current.company)
    for character in match_state.list_in_play(match):
        others = len(match_state.list_in_zone(match, character.zone)) - 1
        measure = measures.get(character.id, match_state.Company())
        if others:
            measure = dataclasses.replace(
                measure, shared_ms=measure.shared_ms + others * duration_ms
            )
        else:
            zone = character.zone
            alone_ms = measure.alone_ms.get(zone, 0) + duration_ms
            measure = dataclasses.replace(
                measure, alone_ms={**measure.alone_ms, zone: alone_ms}
            )
        measures[character.id] = measure
    return measures


def _move_clock(match: match_state.Match, now_ms: int) -> match_state.Match:
    """Move the clock to a moment before which nothing happens.

    Args:
        match: State of the match.
        now_ms: The moment. The clock never goes back.

    Returns:
        The new state.
    """
    if now_ms <= match.now_ms:
        return match
    if match.phase == "map" and match.ais_to_enter:
        company = _measure_company(match, now_ms - match.now_ms)
        match = dataclasses.replace(
            match, current=dataclasses.replace(match.current, company=company)
        )
    return dataclasses.replace(match, now_ms=now_ms)


def _remove_person(
    match: match_state.Match, character: match_state.Character
) -> match_state.Match:
    """Take out somebody who will not come back.

    Args:
        match: State of the match.
        character: The character of that person.

    Returns:
        The new state. Nothing changes for the others while an AI plays with
        the character.
    """
    has_control = character.status == "in_play" and not character.is_ai
    character = dataclasses.replace(character, has_person=False)
    if not has_control or match.phase == "reveal":
        return match_state.replace_characters(match, [character])
    character = dataclasses.replace(character, status="gone", walk=None)
    match = decisions.forget_encounters(
        decisions.stop_repair(
            match_state.replace_characters(match, [character]), character.id
        ),
        character.zone,
    )
    return phases.end_match(match) if phases.is_over(match) else match


def _has_crossed(character: match_state.Character, now_ms: int) -> bool:
    """Tell whether a character has just walked into another zone.

    Args:
        character: The character.
        now_ms: Moment.

    Returns:
        Whether its state still has the previous zone.
    """
    crossing = walking.find_crossing(character, now_ms)
    return crossing is not None and crossing <= now_ms


def _change_zones(
    match: match_state.Match, crossed: Sequence[match_state.Character]
) -> match_state.Match:
    """Put some characters in the zone where they have just walked.

    Args:
        match: State of the match.
        crossed: Everybody who enters another zone at this moment. They go
            together, so that no state has somebody in two places.

    Returns:
        The new state.
    """
    moved = [
        dataclasses.replace(
            c, zone=walking.get_zone(walking.locate(c, match.now_ms))
        )
        for c in crossed
    ]
    return decisions.forget_encounters(
        match_state.replace_characters(match, moved),
        *(c.zone for c in (*crossed, *moved)),
    )


def _take_step(match: match_state.Match) -> match_state.Match:
    """Do the first thing that is due at the moment of the state.

    Args:
        match: State at the time that `find_next_change` returned.

    Returns:
        The new state.
    """
    now_ms = match.now_ms
    in_play = match_state.list_in_play(match)
    crossed = [c for c in in_play if _has_crossed(c, now_ms)]
    if crossed:
        return _change_zones(match, crossed)
    for character in in_play:
        repair = character.repair_ends_at_ms
        if repair is not None and repair <= now_ms:
            return decisions.end_repair(match, character)
    for character in in_play:
        absence = _find_absence_end(character)
        if absence is not None and absence <= now_ms:
            return _remove_person(match, character)
    return phases.end_phase(match)


def advance(match: match_state.Match, now_ms: int) -> Outcome:
    """Let the time pass.

    Args:
        match: State of the match.
        now_ms: Current time.

    Returns:
        What happened until then.
    """
    steps = []
    while True:
        change = find_next_change(match)
        if change is None or change > now_ms:
            break
        match = _take_step(_move_clock(match, change))
        steps.append(match)
    match = _move_clock(match, now_ms)
    return Outcome(match, (*steps, match))


def _add_step(outcome: Outcome, match: match_state.Match) -> Outcome:
    """Add a state to what has already happened.

    Args:
        outcome: What happened before.
        match: The new state.

    Returns:
        Everything that happened.
    """
    return Outcome(match, (*outcome.steps, match))


def apply(
    match: match_state.Match,
    participant: match_state.Participant,
    action: actions.ClientAction,
    now_ms: int,
) -> Outcome:
    """Let the time pass and do what a participant asks for.

    Args:
        match: State of the match.
        participant: Who asks: a person, or the AI that took their character.
        action: What they ask for.
        now_ms: Current time.

    Returns:
        What happened. A rejected action changes nothing.
    """
    outcome = advance(match, now_ms)
    try:
        changed = decisions.apply_action(outcome.match, participant, action)
    except decisions.RejectedError as error:
        return dataclasses.replace(outcome, rejection=error.code)
    return _add_step(outcome, changed)


def record_presence(
    match: match_state.Match,
    seat: str,
    absent_since_ms: int | None,
    now_ms: int,
) -> Outcome:
    """Record that a person lost the connection, or that they came back.

    Args:
        match: State of the match.
        seat: Their seat.
        absent_since_ms: Their last sign, or nothing when they are connected.
        now_ms: Current time.

    Returns:
        What happened. Nobody else is told.
    """
    outcome = advance(match, now_ms)
    character = match_state.find_by_seat(outcome.match, seat)
    if character is None or not character.has_person:
        return outcome
    changed = dataclasses.replace(character, absent_since_ms=absent_since_ms)
    return _add_step(
        outcome, match_state.replace_characters(outcome.match, [changed])
    )


def remove_person(match: match_state.Match, seat: str, now_ms: int) -> Outcome:
    """Take out a person who decided to leave.

    Args:
        match: State of the match.
        seat: Their seat.
        now_ms: Current time.

    Returns:
        What happened.
    """
    outcome = advance(match, now_ms)
    character = match_state.find_by_seat(outcome.match, seat)
    if character is None or not character.has_person:
        return outcome
    return _add_step(outcome, _remove_person(outcome.match, character))


def _add_delay(time_ms: int | None, delay_ms: int) -> int | None:
    """Delay a time that may be missing.

    Args:
        time_ms: The time, or nothing.
        delay_ms: The delay.

    Returns:
        The new time, or nothing.
    """
    return None if time_ms is None else time_ms + delay_ms


def add_pause(match: match_state.Match, pause_ms: int) -> match_state.Match:
    """Delay everything that was going on, after a time without a server.

    Args:
        match: Last saved state.
        pause_ms: Time that the match stood still.

    Returns:
        The state, as if that time had not passed.
    """
    characters = tuple(
        dataclasses.replace(
            c,
            walk=c.walk
            and dataclasses.replace(
                c.walk, started_at_ms=c.walk.started_at_ms + pause_ms
            ),
            repair_ends_at_ms=_add_delay(c.repair_ends_at_ms, pause_ms),
            absent_since_ms=_add_delay(c.absent_since_ms, pause_ms),
        )
        for c in match.characters
    )
    encounters = {
        zone: started + pause_ms
        for zone, started in match.current.encounters.items()
    }
    return dataclasses.replace(
        match,
        now_ms=match.now_ms + pause_ms,
        phase_ends_at_ms=match.phase_ends_at_ms + pause_ms,
        characters=characters,
        current=dataclasses.replace(match.current, encounters=encounters),
    )
