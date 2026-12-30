/**
 * @file Test the geometry of the map.
 */

import {expect, test} from 'vitest';

import {
  findPath,
  findTile,
  getZone,
  isFree,
  measureMap,
  projectTile,
  separateCharacters,
} from '../src/services/station_map.ts';
import {STATION} from './station.ts';

test('the drawing has the size of the design', () => {
  expect(measureMap(STATION)).toEqual({x: 880, y: 580});
  expect(projectTile(STATION, {x: 0, y: 0})).toEqual({x: 440, y: 96});
});

test('a tap on the center of any tile finds that tile', () => {
  for (let y = 0; y < STATION.height; y++) {
    for (let x = 0; x < STATION.width; x++) {
      const corner = projectTile(STATION, {x, y});
      const center = {x: corner.x, y: corner.y + 12};
      expect(findTile(STATION, center)).toEqual({x, y});
    }
  }
});

test('a tap outside the station finds a tile of its border', () => {
  expect(findTile(STATION, {x: 440, y: -500})).toEqual({x: 0, y: 0});
  expect(findTile(STATION, {x: 440, y: 5000})).toEqual({x: 16, y: 16});
});

test('walls and furniture are not free, and walls count as hallway', () => {
  expect(isFree(STATION, {x: 6, y: 0})).toBe(false);
  expect(isFree(STATION, {x: 2, y: 0})).toBe(false);
  expect(isFree(STATION, {x: -1, y: 0})).toBe(false);
  expect(isFree(STATION, {x: 6, y: 3})).toBe(true);
  expect(getZone(STATION, {x: 6, y: 0})).toBe('hallway');
});

test('a path only crosses free tiles, one step at a time', () => {
  const path = findPath(STATION, {x: 11, y: 3}, {x: 3, y: 12});
  expect(path.at(0)).toEqual({x: 11, y: 3});
  expect(path.at(-1)).toEqual({x: 3, y: 12});
  for (const [i, tile] of path.entries()) {
    expect(isFree(STATION, tile)).toBe(true);
    const next = path[i + 1];
    if (!next) continue;
    expect(Math.abs(tile.x - next.x) + Math.abs(tile.y - next.y)).toBe(1);
  }
});

test('a path to a taken tile ends next to it', () => {
  const path = findPath(STATION, {x: 3, y: 3}, {x: 2, y: 0});
  expect(path.at(-1)).toEqual({x: 2, y: 1});
});

test('nobody covers anybody on the same tile', () => {
  const tile = {x: 3, y: 3};
  const ids = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8'];
  const moves = separateCharacters(
    new Map([
      ...ids.map((id) => [id, tile] as const),
      ['alone', {x: 4, y: 3}] as const,
    ]),
  );
  expect(moves.get('c1')).toEqual({x: 0, y: 0});
  expect(moves.get('alone')).toEqual({x: 0, y: 0});
  const places = ids.map((id) => JSON.stringify(moves.get(id)));
  expect(new Set(places).size).toBe(ids.length);
});
