/**
 * @file Hold a small copy of the station and a provider for the tests.
 */

import type {Station, Tile, Zone} from '../src/protocol.ts';

const PLAN = [
  'LLLLLL#...#KKKKKK',
  'LLLLLL#...#KKKKKK',
  'LLLLLL#...#KKKKKK',
  'LLLLLL.....KKKKKK',
  'LLLLLL#...#KKKKKK',
  'LLLLLL#...#KKKKKK',
  '###.###...###.###',
  '.................',
  '.................',
  '.................',
  '###.###...###.###',
  'EEEEEE#...#SSSSSS',
  'EEEEEE#...#SSSSSS',
  'EEEEEE.....SSSSSS',
  'EEEEEE#...#SSSSSS',
  'EEEEEE#...#SSSSSS',
  'EEEEEE#...#SSSSSS',
];
const ZONES: Record<string, Zone> = {
  'L': 'laboratory',
  'K': 'kitchen',
  'E': 'engines',
  'S': 'storage',
  '.': 'hallway',
};

export const STATION: Station = {
  width: 17,
  height: 17,
  zones: PLAN.map((row) => [...row].map((letter) => ZONES[letter] ?? null)),
  walls: PLAN.flatMap((row, y) =>
    [...row].flatMap((letter, x): Tile[] => (letter === '#' ? [{x, y}] : [])),
  ),
  furniture: [
    {x: 1, y: 0, width: 3, depth: 1, height: 20, color: '#c79bff'},
    {x: 12, y: 0, width: 4, depth: 1, height: 22, color: '#ff9a3d'},
  ],
  stops: {
    laboratory: {x: 3, y: 3},
    kitchen: {x: 12, y: 2},
    engines: {x: 3, y: 12},
    storage: {x: 13, y: 13},
  },
};

export const PROVIDER = {
  name: 'example',
  model: 'example/one',
  may_train: false,
};
