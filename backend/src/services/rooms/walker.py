"""Decide where the character of an AI goes, without calls to the model.

It only reads the view of the character, and asks for the same actions as a
person: the server computes the same kind of path for both.
"""

import collections
from collections.abc import Mapping
from collections.abc import Sequence
import dataclasses
import random
from typing import Final

from src.io.schemas import actions
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import views
from src.services.rooms import habits as habits_lib
from src.transforms import station_map
from src.transforms import walking

_MS: Final = 1000
_ACTION_ID: Final = "ai"

# Stand still for as long as this person did, most of the times, and for a
# common time in the others.
_OWN_REST_SHARE: Final = 0.65
_REST_VARIATION: Final = (0.7, 1.3)
_COMMON_REST_S: Final = (1.5, 9.0)
_MIN_REST_S: Final = 0.6
_MAX_REST_S: Final = 60.0

# Weigh what this person did against these invented actions of anybody.
_COMMON_MOVES: Final = 4
_COMMON_REPAIRS: Final = 2
_COMMON_STOPS: Final = 2

# Do not leave in the middle of a conversation.
_CONVERSATION_MS: Final = 10_000
# Choose nothing new when the map is about to end.
_LAST_MS: Final = 4_000

# Accept most of the invitations to repair, and wait this long for help.
_HELP_SHARE: Final = 0.85
_PATIENCE_S: Final = (6.0, 15.0)

_BROKEN_ROOM_WEIGHT: Final = 4.0
_REPAIRED_ROOM_WEIGHT: Final = 1.5
_SAME_ZONE_WEIGHT: Final = 1.0
_HALLWAY_WEIGHT: Final = 1.0


def is_invited(view: views.PlayerView) -> bool:
    """Tell whether somebody asks this character for help to repair.

    Args:
        view: What the character sees.

    Returns:
        Whether there is a repair in its room that it can join.
    """
    repair = view.room_repair
    return (
        repair is not None
        and repair.ends_at_ms is None
        and view.own.character not in repair.characters
        and view.repairs < view.repairs_goal
    )


def _group_tiles() -> Mapping[names.Zone, Sequence[station.Tile]]:
    """Group the tiles where a character can stand by their zone.

    Returns:
        The tiles of each zone, always in the same order.
    """
    groups: dict[names.Zone, list[station.Tile]] = collections.defaultdict(list)
    for tile in sorted(station_map.WALKABLE_TILES, key=lambda t: (t.y, t.x)):
        groups[walking.get_zone(tile)].append(tile)
    return groups


_TILES: Final = _group_tiles()


@dataclasses.dataclass(frozen=True)
class Step:
    """Hold the next thing to do.

    Attributes:
        action: What to ask for, or nothing to stay.
        busy_s: Seconds that it takes.
    """

    action: actions.Move | actions.Repair | None = None
    busy_s: float = 0.0


class Walker:
    """Walk and repair like a person who played until now."""

    def __init__(
        self, habits: habits_lib.Habits, chance: random.Random
    ) -> None:
        """Create the walker of a character.

        Args:
            habits: How its person moved.
            chance: Origin of the choices.
        """
        self._habits = habits
        self._chance = chance
        # Decide only once in each visit whether to repair.
        self._decided_visit: tuple[int, names.Zone] | None = None

    def choose_rest_s(self) -> float:
        """Choose how long to stand still.

        Returns:
            Seconds.
        """
        rest_s = self._chance.uniform(*_COMMON_REST_S)
        own = self._habits.rests_ms
        if own and self._chance.random() < _OWN_REST_SHARE:
            variation = self._chance.uniform(*_REST_VARIATION)
            rest_s = self._chance.choice(own) / _MS * variation
        return min(max(rest_s, _MIN_REST_S), _MAX_REST_S)

    def is_willing_to_help(self, view: views.PlayerView) -> bool:
        """Decide whether to help whoever asks for it.

        Args:
            view: What the character sees.

        Returns:
            Whether to repair with them.
        """
        return is_invited(view) and self._chance.random() < _HELP_SHARE

    def choose_step(self, view: views.PlayerView) -> Step:
        """Choose what to do now.

        Args:
            view: What the character sees, in the map.

        Returns:
            The step.
        """
        own = next(
            (
                p.tile
                for p in view.positions
                if p.character == view.own.character
            ),
            None,
        )
        is_ending = view.phase_ends_at_ms - view.now_ms < _LAST_MS
        if own is None or is_ending or self._is_talking(view, own):
            return Step()
        repair = view.room_repair
        is_repairing = (
            repair is not None
            and repair.ends_at_ms is not None
            and view.own.character in repair.characters
        )
        if is_repairing:
            return Step()
        zone = walking.get_zone(own)
        if self._is_worth_repairing(view, zone):
            return Step(
                actions.Repair(id=_ACTION_ID),
                self._chance.uniform(*_PATIENCE_S),
            )
        destination = self._choose_tile(view, own, zone)
        path = walking.find_path(own, destination) or (own,)
        if len(path) == 1:
            return Step()
        self._decided_visit = None
        return Step(
            actions.Move(id=_ACTION_ID, to=destination),
            (len(path) - 1) * walking.STEP_MS / _MS,
        )

    def _is_talking(self, view: views.PlayerView, own: station.Tile) -> bool:
        """Tell whether the character is in a conversation.

        Args:
            view: What it sees.
            own: Its tile.

        Returns:
            Whether somebody has just talked there, and is still there.
        """
        if len(view.positions) <= 1 or not view.chat:
            return False
        last = view.chat[-1]
        return (
            last.room == walking.get_zone(own)
            and view.now_ms - last.said_at_ms < _CONVERSATION_MS
        )

    def _is_worth_repairing(
        self, view: views.PlayerView, zone: names.Zone
    ) -> bool:
        """Decide whether to repair the room, once in each visit.

        Args:
            view: What the character sees.
            zone: Where it is.

        Returns:
            Whether to repair it.
        """
        is_useful = (
            zone != "hallway"
            and zone not in view.repaired_rooms
            and view.repairs < view.repairs_goal
            and view.room_repair is None
        )
        visit = (view.round, zone)
        if not is_useful or self._decided_visit == visit:
            return False
        self._decided_visit = visit
        share = (self._habits.repairs + _COMMON_REPAIRS) / (
            self._habits.moves + _COMMON_MOVES
        )
        return self._chance.random() < share

    def _choose_tile(
        self, view: views.PlayerView, own: station.Tile, zone: names.Zone
    ) -> station.Tile:
        """Choose where to go.

        Args:
            view: What the character sees.
            own: Its tile.
            zone: Its zone.

        Returns:
            The tile. It may be another one of the same zone.
        """
        zones = sorted(_TILES)
        weights = []
        for option in zones:
            if option == zone:
                weights.append(_SAME_ZONE_WEIGHT)
            elif option == "hallway":
                weights.append(_HALLWAY_WEIGHT)
            elif option in view.repaired_rooms:
                weights.append(_REPAIRED_ROOM_WEIGHT)
            else:
                weights.append(_BROKEN_ROOM_WEIGHT)
        chosen = self._chance.choices(zones, weights)[0]
        stop_share = (self._habits.moves_to_stops + _COMMON_STOPS) / (
            self._habits.moves + _COMMON_MOVES
        )
        if chosen != "hallway" and self._chance.random() < stop_share:
            stop = station_map.STATION.stops[chosen]
            if stop != own:
                return stop
        return self._chance.choice(_TILES[chosen])
