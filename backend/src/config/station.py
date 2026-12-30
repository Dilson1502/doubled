"""Draw the station where the characters walk."""

from typing import Final

from src.io.schemas import names
from src.io.schemas import station

WALL: Final = "#"

ZONES: Final[dict[str, names.Zone]] = {
    "L": "laboratory",
    "K": "kitchen",
    "E": "engines",
    "S": "storage",
    ".": "hallway",
}

# Draw one character per tile: a wall or the first letter of the zone. The
# doors belong to the hallway.
PLAN: Final = (
    "LLLLLL#...#KKKKKK",
    "LLLLLL#...#KKKKKK",
    "LLLLLL#...#KKKKKK",
    "LLLLLL.....KKKKKK",
    "LLLLLL#...#KKKKKK",
    "LLLLLL#...#KKKKKK",
    "###.###...###.###",
    ".................",
    ".................",
    ".................",
    "###.###...###.###",
    "EEEEEE#...#SSSSSS",
    "EEEEEE#...#SSSSSS",
    "EEEEEE.....SSSSSS",
    "EEEEEE#...#SSSSSS",
    "EEEEEE#...#SSSSSS",
    "EEEEEE#...#SSSSSS",
)

# List x, y, width, depth, height in pixels and color, as in the wireframes.
FURNITURE: Final = (
    station.Furniture(1, 0, 3, 1, 20, "#c79bff"),
    station.Furniture(0, 3, 1, 2, 36, "#5fd4e8"),
    station.Furniture(4, 4, 1, 1, 16, "#c79bff"),
    station.Furniture(12, 0, 4, 1, 22, "#ff9a3d"),
    station.Furniture(16, 1, 1, 2, 38, "#f4ecd8"),
    station.Furniture(13, 3, 2, 1, 14, "#ffc94a"),
    station.Furniture(0, 12, 1, 3, 38, "#6aa8ff"),
    station.Furniture(3, 14, 2, 2, 28, "#6aa8ff"),
    station.Furniture(12, 11, 1, 1, 20, "#9be05a"),
    station.Furniture(15, 11, 2, 1, 30, "#9be05a"),
    station.Furniture(15, 14, 1, 2, 20, "#9be05a"),
    station.Furniture(12, 15, 1, 1, 16, "#ffc94a"),
    station.Furniture(8, 8, 1, 1, 16, "#ff6b57"),
)

# Send there whoever taps the name of a room instead of a tile.
STOPS: Final[dict[names.Room, station.Tile]] = {
    "laboratory": station.Tile(3, 3),
    "kitchen": station.Tile(12, 2),
    "engines": station.Tile(3, 12),
    "storage": station.Tile(13, 13),
}
