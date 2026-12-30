"""Find the paths of the station and where a walking character is."""

from collections.abc import Mapping
import functools
from typing import Final

from src.io.schemas import names
from src.io.schemas import station
from src.transforms import match_state
from src.transforms import station_map

# Take this time for each tile: crossing the whole station takes about 6
# seconds of the 75 of the map.
STEP_MS: Final = 250

_SIDES: Final = ((1, 0), (-1, 0), (0, 1), (0, -1))


def get_zone(tile: station.Tile) -> names.Zone:
    """Return the zone of a tile where a character can stand.

    Args:
        tile: The tile.

    Returns:
        Its zone.

    Raises:
        ValueError: If it is a wall.
    """
    zone = station_map.STATION.zones[tile.y][tile.x]
    if zone is None:
        raise ValueError("A wall has no zone")
    return zone


@functools.cache
def _find_next_tiles(
    destination: station.Tile,
) -> Mapping[station.Tile, station.Tile]:
    """Find, for every tile, the next one in the shortest way to another.

    Args:
        destination: Where the paths end. There are few, so all are remembered.

    Returns:
        The next tile of each one.
    """
    following = {destination: destination}
    pending = [destination]
    for tile in pending:
        for x, y in _SIDES:
            near = station.Tile(tile.x + x, tile.y + y)
            if near in station_map.WALKABLE_TILES and near not in following:
                following[near] = tile
                pending.append(near)
    return following


def find_path(
    origin: station.Tile, destination: station.Tile
) -> tuple[station.Tile, ...] | None:
    """Find the shortest path between two tiles.

    Args:
        origin: First tile.
        destination: Last tile.

    Returns:
        Every tile, with both ends, or nothing when there is no path.
    """
    if destination not in station_map.WALKABLE_TILES:
        return None
    following = _find_next_tiles(destination)
    path = [origin]
    while path[-1] != destination:
        path.append(following[path[-1]])
    return tuple(path)


def count_steps(walk: match_state.Walk, now_ms: int) -> int:
    """Count the tiles that a character has already left behind.

    Args:
        walk: Its walk.
        now_ms: Moment.

    Returns:
        Position in the path of the tile where it is.
    """
    steps = (now_ms - walk.started_at_ms) // STEP_MS
    return min(max(steps, 0), len(walk.path) - 1)


def locate(character: match_state.Character, now_ms: int) -> station.Tile:
    """Locate a character, also in the middle of a walk.

    Args:
        character: The character.
        now_ms: Moment.

    Returns:
        Its tile.
    """
    if character.walk is None:
        return character.tile
    return character.walk.path[count_steps(character.walk, now_ms)]


def is_walking(character: match_state.Character, now_ms: int) -> bool:
    """Tell whether a character has not arrived yet.

    Args:
        character: The character.
        now_ms: Moment.

    Returns:
        Whether it is walking.
    """
    walk = character.walk
    return walk is not None and count_steps(walk, now_ms) < len(walk.path) - 1


def find_crossing(character: match_state.Character, now_ms: int) -> int | None:
    """Find when a walking character enters another zone.

    Args:
        character: The character.
        now_ms: Moment.

    Returns:
        The time, or nothing when it stays in its zone.
    """
    walk = character.walk
    if walk is None:
        return None
    for step in range(count_steps(walk, now_ms), len(walk.path)):
        if get_zone(walk.path[step]) != character.zone:
            return walk.started_at_ms + step * STEP_MS
    return None
