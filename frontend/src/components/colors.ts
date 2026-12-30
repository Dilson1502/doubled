/**
 * @file Hold the colors of the players and of the rooms.
 */

import type {Color, Zone} from '../protocol.ts';

export const COLORS: Readonly<Record<Color, string>> = {
  yellow: '#ffc94a',
  pink: '#ff8fb1',
  blue: '#6aa8ff',
  green: '#9be05a',
  orange: '#ff9a3d',
  purple: '#c79bff',
  // Choose these two, which the design left open for rooms of 8.
  red: '#e5484d',
  white: '#f4ecd8',
};

/** Color the wall and the floor of each room when people talk in it. */
export const ROOM_COLORS: Readonly<
  Record<Zone, {readonly wall: string; readonly floor: string}>
> = {
  hallway: {wall: '#2c2350', floor: '#6a5bb0'},
  laboratory: {wall: '#40325f', floor: '#c79bff'},
  kitchen: {wall: '#5a3420', floor: '#ff9a3d'},
  engines: {wall: '#1f3a66', floor: '#6aa8ff'},
  storage: {wall: '#33502a', floor: '#9be05a'},
};

/** Color the two kinds of tile of each room, as on a chess board. */
export const TILE_COLORS: Readonly<Record<Zone, readonly [string, string]>> = {
  hallway: ['#3d3468', '#463c76'],
  laboratory: ['#6b4f93', '#765aa0'],
  kitchen: ['#8a5530', '#97603a'],
  engines: ['#345a94', '#3d66a4'],
  storage: ['#4d7a35', '#58883e'],
};
