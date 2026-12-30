"""Test the map of the station."""

from src.config import station as drawing
from src.io.schemas import station
from src.transforms import station_map


def test_every_row_has_the_same_width() -> None:
    assert {len(row) for row in drawing.PLAN} == {station_map.STATION.width}


def test_nobody_walks_through_walls_or_furniture() -> None:
    walkable = station_map.WALKABLE_TILES
    assert not walkable.intersection(station_map.STATION.walls)
    for piece in station_map.STATION.furniture:
        assert station.Tile(piece.x, piece.y) not in walkable


def test_every_door_is_open_and_the_closed_corner_is_not() -> None:
    walkable = station_map.WALKABLE_TILES
    for x, y in ((3, 6), (6, 3), (13, 6), (10, 3), (3, 10), (13, 10)):
        assert station.Tile(x, y) in walkable
    assert station.Tile(16, 0) not in walkable


def test_every_stop_is_a_free_tile_of_its_room() -> None:
    for room, tile in station_map.STATION.stops.items():
        assert tile in station_map.WALKABLE_TILES
        assert station_map.STATION.zones[tile.y][tile.x] == room
