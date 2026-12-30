"""Define the map of the station."""

import dataclasses

from src.io.schemas import names


@dataclasses.dataclass(frozen=True)
class Tile:
    """Hold the place of a tile.

    Attributes:
        x: Column, from 0.
        y: Row, from 0.
    """

    x: int
    y: int


@dataclasses.dataclass(frozen=True)
class Furniture:
    """Hold a block that nobody can cross.

    Attributes:
        x: Column of its first tile.
        y: Row of its first tile.
        width: Tiles that it takes along x.
        depth: Tiles that it takes along y.
        height: Height of the drawing, in pixels.
        color: Color of the drawing, in hexadecimal.
    """

    x: int
    y: int
    width: int
    depth: int
    height: int
    color: str


@dataclasses.dataclass(frozen=True)
class Station:
    """Hold the whole map.

    Attributes:
        width: Tiles along x.
        height: Tiles along y.
        zones: Zone of each tile, by row and column. Walls have none.
        walls: Tiles with a wall.
        furniture: Blocks inside the rooms.
        stops: Tile where the shortcut of each room leads.
    """

    width: int
    height: int
    zones: tuple[tuple[names.Zone | None, ...], ...]
    walls: tuple[Tile, ...]
    furniture: tuple[Furniture, ...]
    stops: dict[names.Room, Tile]
