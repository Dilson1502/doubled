/**
 * @file Test that the simulated match goes from the room to the end.
 */

import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {SimulatedGame} from '../src/simulation/game.ts';
import {STATION} from './station.ts';

const MATCH_MS = 20 * 60 * 1000;

beforeEach(() => {
  vi.useFakeTimers();
  // Keep everybody still, and make this player a crew member.
  vi.spyOn(Math, 'random').mockReturnValue(0.9);
});
afterEach(() => vi.useRealTimers());

/**
 * Create a room and wait until everybody is ready.
 * @param ais AIs in the room.
 * @return The game.
 */
function fillRoom(ais: number): SimulatedGame {
  const game = new SimulatedGame(STATION);
  game.createRoom('Ana', 'en', {lives: 2, ais});
  vi.advanceTimersByTime(10_000);
  if (ais > 0) game.sendInterview(['a', 'b', 'c', 'd']);
  return game;
}

test('a room fills up and waits for the interview of the host', () => {
  const game = new SimulatedGame(STATION);
  game.createRoom('Ana', 'en', {lives: 2, ais: 1});
  vi.advanceTimersByTime(10_000);
  expect(game.getState().lobby?.seats).toHaveLength(6);
  expect(game.getState().lobby?.can_start).toBe(false);
  game.sendInterview(['a', 'b', 'c', 'd']);
  expect(game.getState().lobby?.can_start).toBe(true);
});

test.each([0, 1])('a match with %i AIs reaches its end', (ais) => {
  const game = fillRoom(ais);
  game.start();
  const phases = new Set<string>();
  game.subscribe(() => {
    phases.add(game.getState().match?.view.phase ?? '');
  });
  vi.advanceTimersByTime(MATCH_MS);
  expect([...phases].sort()).toEqual([
    'map',
    'meeting',
    'result',
    'topic',
    'vote',
  ]);
  const {match} = game.getState();
  expect(match?.ending?.topics).toHaveLength(match?.view.round ?? 0);
  const enemies = game.getState().match?.ending?.enemies ?? [];
  expect(enemies.map(({role}) => role)).toEqual(
    ais === 0 ? ['impostor'] : ['impostor', 'ai'],
  );
});

test('the player only receives the characters of the same zone', () => {
  const game = fillRoom(1);
  game.start();
  vi.advanceTimersByTime(1000);
  const see = () =>
    game.getState().match?.view.positions.map((p) => p.character);
  expect(see()?.sort()).toEqual(['c1', 'c3']);
  game.act({type: 'move', to: STATION.stops.storage});
  vi.advanceTimersByTime(20_000);
  expect(see()?.sort()).toEqual(['c1', 'c6']);
});

test('a repair needs two people and five seconds without moving', () => {
  const game = fillRoom(1);
  const readRepair = () => game.getState().match?.view.room_repair;
  game.start();
  game.act({type: 'repair'});
  expect(readRepair()).toEqual({characters: ['c1'], ends_at_ms: null});
  vi.advanceTimersByTime(2000);
  expect(readRepair()?.characters).toEqual(['c1', 'c3']);
  game.act({type: 'move', to: {x: 12, y: 4}});
  expect(readRepair()).toBeNull();
  vi.advanceTimersByTime(5000);
  expect(game.getState().match?.view.repairs).toBe(0);
  game.act({type: 'repair'});
  vi.advanceTimersByTime(7000);
  expect(game.getState().match?.view.repairs).toBe(1);
});

test('the meeting shows the answer of the player to the topic', () => {
  const game = fillRoom(1);
  game.start();
  vi.advanceTimersByTime(76_000);
  expect(game.getState().match?.view.own.topic).not.toBeNull();
  game.act({type: 'answer_topic', named: 'c4'});
  expect(game.getState().match?.view.answers).toEqual([]);
  vi.advanceTimersByTime(20_000);
  expect(game.getState().match?.view.answers).toContainEqual({
    character: 'c1',
    named: 'c4',
  });
});
