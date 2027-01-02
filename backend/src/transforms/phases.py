"""Move a match from one phase to the next one."""

from collections.abc import Callable
import dataclasses
import random
from typing import Final

from src.config import rules
from src.io.schemas import names
from src.io.schemas import station
from src.transforms import match_state
from src.transforms import voting
from src.transforms import walking

_MS: Final = 1000

# Gather the characters here, around the table of the hallway, to start the
# match and in every meeting. There is a tile for each player.
_MEETING_TILES: Final = (
    station.Tile(7, 7),
    station.Tile(8, 7),
    station.Tile(9, 7),
    station.Tile(9, 8),
    station.Tile(9, 9),
    station.Tile(8, 9),
    station.Tile(7, 9),
    station.Tile(7, 8),
)


def get_meeting_tile(position: int) -> station.Tile:
    """Return the place of a character around the table.

    Args:
        position: Position of the character in the match.

    Returns:
        Its tile.
    """
    return _MEETING_TILES[position]


def _start_phase(
    match: match_state.Match, phase: names.Phase, duration_s: int
) -> match_state.Match:
    """Start a phase now.

    Args:
        match: State of the match.
        phase: The phase.
        duration_s: How long it takes.

    Returns:
        The new state.
    """
    return dataclasses.replace(
        match,
        phase=phase,
        phase_ends_at_ms=match.now_ms + duration_s * _MS,
    )


def _gather(match: match_state.Match) -> match_state.Match:
    """Stop everybody and gather them around the table.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    gathered = []
    for position, character in enumerate(match.characters):
        tile = get_meeting_tile(position)
        gathered.append(
            dataclasses.replace(
                character,
                tile=tile,
                zone=walking.get_zone(tile),
                walk=None,
                is_asking_for_help=False,
                repair_ends_at_ms=None,
                repair_partner=None,
            )
        )
    return match_state.replace_characters(match, gathered)


def _choose_victim(
    match: match_state.Match,
) -> tuple[match_state.Character, names.Zone] | None:
    """Choose whom an AI replaces: the loneliest character of the round.

    Args:
        match: State when the time of the map ends, before the meeting.

    Returns:
        The character and the zone where it was taken, or nothing when nobody
        can be replaced.
    """
    options = [
        c
        for c in match_state.list_in_play(match)
        if c.has_person and not c.is_impostor and c.replaced_round is None
    ]
    # Leave alone whoever lost the connection, unless there is nobody else.
    options = [c for c in options if c.absent_since_ms is None] or options
    if not options:
        return None
    company = {
        c.id: match.current.company.get(c.id, match_state.Company())
        for c in options
    }

    def measure(character: match_state.Character) -> tuple[int, int]:
        """Measure the loneliness of a character.

        Args:
            character: The character.

        Returns:
            Its time alone and, for when nobody was, its time with others,
            which counts against it.
        """
        record = company[character.id]
        alone = sum(record.alone_ms.values())
        return alone, 0 if alone else -record.shared_ms

    loneliest = max(measure(c) for c in options)
    victim = random.Random(f"{match.seed}:victim:{match.round}").choice([
        c for c in options if measure(c) == loneliest
    ])
    alone_ms = company[victim.id].alone_ms
    if not alone_ms:
        return victim, victim.zone
    return victim, max(alone_ms, key=lambda zone: alone_ms[zone])


def _bring_ai(match: match_state.Match) -> match_state.Match:
    """Let one of the waiting AIs replace somebody.

    Args:
        match: State when the time of the map ends, before the meeting.

    Returns:
        The new state. Only who controls the character changes.
    """
    chosen = _choose_victim(match) if match.ais_to_enter else None
    if chosen is None:
        return match
    victim, zone = chosen
    match = match_state.replace_characters(
        match,
        [dataclasses.replace(victim, is_ai=True, replaced_round=match.round)],
    )
    return dataclasses.replace(
        match, ais_to_enter=match.ais_to_enter - 1, clue=zone
    )


def _announce_eliminations(match: match_state.Match) -> match_state.Match:
    """Let everybody know whom the impostor eliminated.

    Args:
        match: State of the match.

    Returns:
        The new state. Without AIs, the clue is about the last elimination. It
        changes now and not before, because it would reveal the moment.
    """
    is_without_ais = not match.ais_to_enter and not any(
        c.replaced_round is not None for c in match.characters
    )
    zone = match.current.eliminated_in
    return dataclasses.replace(
        match,
        unannounced=frozenset(),
        clue=zone if is_without_ais and zone else match.clue,
    )


def is_over(match: match_state.Match) -> bool:
    """Tell whether there is nothing left to play.

    Args:
        match: State of the match.

    Returns:
        Whether there are no enemies, or no real crew member who can vote.
    """
    has_enemies = match_state.has_impostor(match) or match_state.has_ai(match)
    has_voters = any(
        c.lives > 0 and not c.is_impostor and not c.is_ai
        for c in match_state.list_in_play(match)
    )
    return not (has_enemies and has_voters)


def end_match(match: match_state.Match) -> match_state.Match:
    """Go to the last phase, which reveals who was who.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    return _start_phase(
        _gather(_announce_eliminations(match)), "reveal", duration_s=0
    )


def _end_map(match: match_state.Match) -> match_state.Match:
    """Ask the topic of the round. An AI may enter just before.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    match = _announce_eliminations(_bring_ai(match))
    if is_over(match):
        return end_match(match)
    match = _gather(match)
    if not match.topics:
        return _start_phase(match, "meeting", rules.MEETING_S)
    return _start_phase(match, "topic", rules.TOPIC_S)


def _end_topic(match: match_state.Match) -> match_state.Match:
    """Show every answer at the same time and start the meeting.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    named = match.current.named
    in_play = match_state.list_in_play(match)
    impostor = next((c.id for c in in_play if c.is_impostor), None)
    record = match_state.TopicRecord(
        round=match.round,
        had_impostor=impostor is not None,
        named=named.get(impostor) if impostor else None,
    )
    match = dataclasses.replace(
        match,
        topic_records=(*match.topic_records, record),
        current=dataclasses.replace(
            match.current, answers={c.id: named.get(c.id) for c in in_play}
        ),
    )
    return _start_phase(match, "meeting", rules.MEETING_S)


def _end_meeting(match: match_state.Match) -> match_state.Match:
    """Start the vote.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    return _start_phase(match, "vote", rules.VOTE_S)


def _end_vote(match: match_state.Match) -> match_state.Match:
    """Count the votes and show the result.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    return _start_phase(voting.resolve_votes(match), "result", rules.RESULT_S)


def _end_result(match: match_state.Match) -> match_state.Match:
    """Start another round, or end the match.

    Args:
        match: State of the match.

    Returns:
        The new state.
    """
    if match.round >= match.limits.rounds or is_over(match):
        return end_match(match)
    match = dataclasses.replace(
        match, round=match.round + 1, current=match_state.RoundFacts()
    )
    return _start_phase(match, "map", rules.MAP_S)


_ENDINGS: Final[
    dict[names.Phase, Callable[[match_state.Match], match_state.Match]]
] = {
    "map": _end_map,
    "topic": _end_topic,
    "meeting": _end_meeting,
    "vote": _end_vote,
    "result": _end_result,
}


def end_phase(match: match_state.Match) -> match_state.Match:
    """End the current phase and start the next one.

    Args:
        match: State in any phase except the last one.

    Returns:
        The new state.
    """
    return _ENDINGS[match.phase](match)
