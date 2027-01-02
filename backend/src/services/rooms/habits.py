"""Measure how a person walks, so that an AI can go on in the same way.

Nobody receives these numbers. They only live with the match.
"""

import dataclasses
from typing import Final

from src.config import rules
from src.io.schemas import actions
from src.transforms import match_state
from src.transforms import station_map
from src.transforms import walking

_MS: Final = 1000
_MAX_RESTS: Final = 20
_STOPS: Final = frozenset(station_map.STATION.stops.values())


@dataclasses.dataclass(frozen=True)
class Habits:
    """Hold how a person has moved in this match.

    Attributes:
        rests_ms: Last times that they stood still before moving again.
        moves: Times that they chose where to go.
        moves_to_stops: How many of them were to the main tile of a room, as
            when somebody taps its name.
        repairs: Repairs that they started.
        busy_until_ms: When their last walk or repair ended. Nobody knows how
            long they will wait for help, so that time counts as a rest.
    """

    rests_ms: tuple[int, ...] = ()
    moves: int = 0
    moves_to_stops: int = 0
    repairs: int = 0
    busy_until_ms: int = 0


def _add_rest(habits: Habits, match: match_state.Match) -> Habits:
    """Add the time that a person has been still until now.

    Args:
        habits: What was known.
        match: State of the match, in the map.

    Returns:
        What is known now. A person who changes their mind did not rest.
    """
    started_ms = match.phase_ends_at_ms - rules.MAP_S * _MS
    rest_ms = match.now_ms - max(started_ms, habits.busy_until_ms)
    if rest_ms <= 0:
        return habits
    rests_ms = (*habits.rests_ms, rest_ms)[-_MAX_RESTS:]
    return dataclasses.replace(habits, rests_ms=rests_ms)


def learn_action(
    habits: Habits,
    match: match_state.Match,
    character_id: str,
    action: actions.ClientAction,
) -> Habits:
    """Learn from something that a person has just done.

    Args:
        habits: What was known.
        match: State after the action.
        character_id: Their character.
        action: What they did.

    Returns:
        What is known now.
    """
    if match.phase != "map":
        return habits
    character = match_state.get_character(match, character_id)
    if isinstance(action, actions.Move):
        walk = character.walk
        walk_ms = (len(walk.path) - 1) * walking.STEP_MS if walk else 0
        return dataclasses.replace(
            _add_rest(habits, match),
            moves=habits.moves + 1,
            moves_to_stops=habits.moves_to_stops + (action.to in _STOPS),
            busy_until_ms=match.now_ms + walk_ms,
        )
    has_started = (
        character.is_asking_for_help or character.repair_ends_at_ms is not None
    )
    if isinstance(action, actions.Repair) and has_started:
        return dataclasses.replace(
            _add_rest(habits, match),
            repairs=habits.repairs + 1,
            busy_until_ms=character.repair_ends_at_ms
            or match.now_ms + rules.REPAIR_S * _MS,
        )
    return habits


def learn_ending(habits: Habits, match: match_state.Match) -> Habits:
    """Learn from how long a person was still when the map ended.

    Without it, somebody who never moved would look the same as somebody of
    whom nothing is known.

    Args:
        habits: What was known.
        match: Last state in the map.

    Returns:
        What is known now.
    """
    return _add_rest(habits, match) if match.phase == "map" else habits
