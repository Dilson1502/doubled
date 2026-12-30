"""Build the map of the station from its drawing."""

from typing import Final

from src.config import station as drawing
from src.io.schemas import station

_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _build_station() -> station.Station:
    """Combine the plan, the furniture and the stops.

    Returns:
        The station.
    """
    tiles = [
        (station.Tile(x, y), mark)
        for y, row in enumerate(drawing.PLAN)
        for x, mark in enumerate(row)
    ]
    return station.Station(
        width=len(drawing.PLAN[0]),
        height=len(drawing.PLAN),
        zones=tuple(
            tuple(drawing.ZONES.get(mark) for mark in row)
            for row in drawing.PLAN
        ),
        walls=tuple(tile for tile, mark in tiles if mark == drawing.WALL),
        furniture=drawing.FURNITURE,
        stops=drawing.STOPS,
    )


def _find_walkable_tiles(place: station.Station) -> frozenset[station.Tile]:
    """Find the tiles without walls or furniture that a stop leads to.

    The corner behind the furniture of the kitchen is empty, but closed.

    Args:
        place: The station.

    Returns:
        The tiles where a character can stand.
    """
    taken = {
        station.Tile(piece.x + i, piece.y + j)
        for piece in place.furniture
        for i in range(piece.width)
        for j in range(piece.depth)
    }.union(place.walls)
    pending = list(place.stops.values())
    found = set(pending)
    while pending:
        tile = pending.pop()
        for x, y in _STEPS:
            near = station.Tile(tile.x + x, tile.y + y)
            is_inside = 0 <= near.x < place.width and 0 <= near.y < place.height
            if is_inside and near not in taken and near not in found:
                found.add(near)
                pending.append(near)
    return frozenset(found)


STATION: Final = _build_station()
WALKABLE_TILES: Final = _find_walkable_tiles(STATION)
