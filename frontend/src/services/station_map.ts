/**
 * @file Turn the tiles of the station into the shapes of an isometric drawing.
 */

import type {Furniture, Station, Tile, Zone} from '../protocol.ts';

/** Hold a point of the drawing, in pixels. */
export interface Point {
  readonly x: number;
  readonly y: number;
}

/** Hold the visible faces of a block, as paths of SVG. */
export interface Faces {
  readonly top: string;
  readonly left: string;
  readonly right: string;
}

const HALF_WIDTH = 24;
const HALF_DEPTH = 12;
const TOP_MARGIN = 96;
const SIDE_MARGIN = 32;
const BOTTOM_MARGIN = 76;

const NEIGHBORS = [
  {x: 1, y: 0},
  {x: -1, y: 0},
  {x: 0, y: 1},
  {x: 0, y: -1},
];

/**
 * Measure the drawing of a station.
 * @param station The station.
 * @return Width and height, in pixels.
 */
export function measureMap(station: Station): Point {
  const tiles = station.width + station.height;
  return {
    x: tiles * HALF_WIDTH + 2 * SIDE_MARGIN,
    y: tiles * HALF_DEPTH + TOP_MARGIN + BOTTOM_MARGIN,
  };
}

/**
 * Find the upper corner of a tile in the drawing.
 * @param station The station.
 * @param tile The tile. It may have decimals.
 * @return The corner.
 */
export function projectTile(station: Station, tile: Tile): Point {
  return {
    x: (tile.x - tile.y + station.height) * HALF_WIDTH + SIDE_MARGIN,
    y: (tile.x + tile.y) * HALF_DEPTH + TOP_MARGIN,
  };
}

/**
 * Find the tile under a point of the drawing.
 * @param station The station.
 * @param point The point.
 * @return The nearest tile of the station.
 */
export function findTile(station: Station, point: Point): Tile {
  const across = (point.x - SIDE_MARGIN) / HALF_WIDTH - station.height;
  const down = (point.y - TOP_MARGIN) / HALF_DEPTH;
  const limit = (value: number, size: number) =>
    Math.max(0, Math.min(size - 1, Math.floor(value)));
  return {
    x: limit((across + down) / 2, station.width),
    y: limit((down - across) / 2, station.height),
  };
}

/**
 * Tell in which zone a tile is. The walls count as hallway.
 * @param station The station.
 * @param tile The tile.
 * @return Its zone.
 */
export function getZone(station: Station, tile: Tile): Zone {
  return station.zones[tile.y]?.[tile.x] ?? 'hallway';
}

/**
 * Tell whether two tiles are the same.
 * @param a One tile.
 * @param b The other one.
 * @return Whether they are.
 */
export function isSameTile(a: Tile, b: Tile): boolean {
  return a.x === b.x && a.y === b.y;
}

/**
 * List the tiles that a piece of furniture takes.
 * @param item The piece.
 * @return Its tiles.
 */
export function listTiles(item: Furniture): Tile[] {
  return Array.from({length: item.width * item.depth}, (_, i) => ({
    x: item.x + (i % item.width),
    y: item.y + Math.floor(i / item.width),
  }));
}

/**
 * Tell whether somebody can stand on a tile.
 * @param station The station.
 * @param tile The tile.
 * @return Whether it is inside, without walls or furniture.
 */
export function isFree(station: Station, tile: Tile): boolean {
  const isInside =
    tile.x >= 0 &&
    tile.y >= 0 &&
    tile.x < station.width &&
    tile.y < station.height;
  return (
    isInside &&
    !station.walls.some((wall) => isSameTile(wall, tile)) &&
    !station.furniture.some((item) =>
      listTiles(item).some((taken) => isSameTile(taken, tile)),
    )
  );
}

/**
 * Draw a block over a tile.
 * @param station The station.
 * @param tile The tile.
 * @param height Height of the block, in pixels. It is 0 for the floor.
 * @return Its faces.
 */
export function drawBlock(station: Station, tile: Tile, height: number): Faces {
  const {x, y} = projectTile(station, tile);
  const middle = y + HALF_DEPTH - height;
  const slope = `${HALF_WIDTH} ${HALF_DEPTH}`;
  return {
    top:
      `M${x} ${y - height}l${slope}l-${slope}` +
      `l-${HALF_WIDTH} -${HALF_DEPTH}z`,
    left:
      `M${x - HALF_WIDTH} ${middle}l${slope}v${height}` +
      `l-${HALF_WIDTH} -${HALF_DEPTH}z`,
    right:
      `M${x + HALF_WIDTH} ${middle}l-${slope}v${height}` +
      `l${HALF_WIDTH} -${HALF_DEPTH}z`,
  };
}

/**
 * Find the shortest path between two tiles. If the destination is taken, go to
 * the nearest free tile. Only the simulation needs it: the server decides the
 * real paths.
 * @param station The station.
 * @param from First tile.
 * @param to Destination.
 * @return The path, with the first tile.
 */
export function findPath(station: Station, from: Tile, to: Tile): Tile[] {
  const label = (tile: Tile) => tile.y * station.width + tile.x;
  const measure = (tile: Tile) =>
    Math.abs(tile.x - to.x) + Math.abs(tile.y - to.y);
  const previous = new Map<number, Tile | null>([[label(from), null]]);
  const queue = [from];
  let best = from;
  for (const tile of queue) {
    if (measure(tile) < measure(best)) best = tile;
    for (const step of NEIGHBORS) {
      const next = {x: tile.x + step.x, y: tile.y + step.y};
      if (previous.has(label(next)) || !isFree(station, next)) continue;
      previous.set(label(next), tile);
      queue.push(next);
    }
  }
  const path = [];
  let tile: Tile | null = best;
  while (tile) {
    path.unshift(tile);
    tile = previous.get(label(tile)) ?? null;
  }
  return path;
}

// Place who shares a tile at both sides first, and then in rows behind.
const PLACES: ReadonlyArray<Point> = [
  {x: 0, y: 0},
  {x: 56, y: 0},
  {x: -56, y: 0},
  {x: 28, y: -44},
  {x: -28, y: -44},
  {x: 84, y: -44},
  {x: -84, y: -44},
  {x: 0, y: -88},
];

/**
 * Separate the characters that stand on the same tile, so that nobody covers
 * anybody.
 * @param tiles Tile of each character that stands still. The first one of a
 *     tile stays in its center.
 * @return How many pixels to move the drawing of each one.
 */
export function separateCharacters(
  tiles: ReadonlyMap<string, Tile>,
): Map<string, Point> {
  const counts = new Map<string, number>();
  const moves = new Map<string, Point>();
  for (const [id, {x, y}] of tiles) {
    const key = `${x} ${y}`;
    const count = counts.get(key) ?? 0;
    counts.set(key, count + 1);
    moves.set(id, PLACES[count % PLACES.length] ?? {x: 0, y: 0});
  }
  return moves;
}
