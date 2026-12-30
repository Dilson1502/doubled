/**
 * @file Invent the people of the simulated matches.
 */

import type {Color, Room, Tile} from '../protocol.ts';

/** Hold a character of the simulation. */
export interface Actor {
  readonly id: string;
  readonly name: string;
  readonly color: Color;
  readonly tile: Tile;
}

export const OWN = 'c1';
export const PINK = 'c2';
export const BLUE = 'c3';
export const GREEN = 'c4';
export const ORANGE = 'c5';
export const PURPLE = 'c6';

/** Place the player first and then the others, as in the design. */
export const CAST: ReadonlyArray<Actor> = [
  {id: OWN, name: 'Dani', color: 'yellow', tile: {x: 11, y: 3}},
  {id: PINK, name: 'Vale', color: 'pink', tile: {x: 3, y: 11}},
  {id: BLUE, name: 'Nico', color: 'blue', tile: {x: 14, y: 2}},
  {id: GREEN, name: 'Caro', color: 'green', tile: {x: 2, y: 2}},
  {id: ORANGE, name: 'Beto', color: 'orange', tile: {x: 2, y: 13}},
  {id: PURPLE, name: 'Lucho', color: 'purple', tile: {x: 13, y: 13}},
];

/** Complete a room of eight. */
export const EXTRAS: ReadonlyArray<Actor> = [
  {id: 'c7', name: 'Maximiliano', color: 'red', tile: {x: 8, y: 7}},
  {id: 'c8', name: 'Sol', color: 'white', tile: {x: 9, y: 9}},
];

export const ROOMS: ReadonlyArray<Room> = [
  'laboratory',
  'kitchen',
  'engines',
  'storage',
];

/** Answer with these sentences, one after the other. */
export const SMALL_TALK: ReadonlyArray<string> = [
  'in engines with caro, all normal',
  'ugh i dont even remember lol why, you suspect me?',
  'Affirmative. I saw nobody in the kitchen.',
  'beto is talking so weird, watch out',
  'i fixed the lab, where were you',
  'wait who was alone with vale??',
];
