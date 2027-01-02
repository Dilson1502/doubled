/**
 * @file Test what the browser keeps of each event.
 */

import {expect, test} from 'vitest';

import type {ServerEvent, Tally, Zone} from '../src/protocol.ts';
import {applyEvent, openMatch} from '../src/services/apply_event.ts';
import {EMPTY_STATE} from '../src/services/game.ts';
import type {MatchState} from '../src/services/game.ts';
import {
  formatTime,
  getRepairStep,
  listLines,
  locateCharacter,
} from '../src/services/match.ts';
import {createView} from '../src/simulation/scenes.ts';

const HEADER = {v: 1, gen: 1, n: 1} as const;
const NOW = 1_000_000;

/**
 * Apply several events to a new match.
 * @param events The events.
 * @return The match.
 */
function play(...events: ServerEvent[]): MatchState {
  const view = {...createView(75), now_ms: NOW + 500};
  const all: ServerEvent[] = [{...HEADER, type: 'view', view}, ...events];
  let state = EMPTY_STATE;
  for (const event of all) state = applyEvent(state, event, NOW);
  if (!state.match) throw new Error('There is no match');
  return state.match;
}

/**
 * Create the event that starts a phase.
 * @param phase The phase.
 * @param round Its round.
 * @return The event.
 */
function startPhase(phase: 'map' | 'vote', round = 2): ServerEvent {
  return {...HEADER, type: 'phase', phase, round, ends_at_ms: NOW};
}

/**
 * Create the result of a vote.
 * @param accused Character that the group accused.
 * @param isRight Whether the group was right.
 * @return The result.
 */
function countVotes(accused: string, isRight: boolean): Tally {
  return {votes: {[accused]: 3}, nobody: 2, accused, is_right: isRight};
}

test('the clock of the browser is corrected with the one of the server', () => {
  expect(play().clockOffsetMs).toBe(500);
});

test('a walk advances with the clock of the server and then stops', () => {
  const path = [
    {x: 1, y: 1},
    {x: 2, y: 1},
    {x: 3, y: 1},
  ];
  const match = play({
    ...HEADER,
    type: 'walked',
    character: 'c3',
    path,
    started_at_ms: NOW + 500,
    step_ms: 100,
  });
  expect(locateCharacter(match, 'c3', NOW)).toEqual(path[0]);
  expect(locateCharacter(match, 'c3', NOW + 150)).toEqual(path[1]);
  expect(locateCharacter(match, 'c3', NOW + 9000)).toEqual(path[2]);
});

test('a character out of sight has no place', () => {
  const match = play({...HEADER, type: 'vanished', character: 'c3'});
  expect(locateCharacter(match, 'c3', NOW)).toBeNull();
});

test('a new round opens the rooms and forgets the news', () => {
  const repair: ServerEvent = {
    ...HEADER,
    type: 'repairs',
    cause: 'repair',
    room: 'kitchen',
    repairs: 4,
    clue: null,
  };
  expect(play(repair).view.repaired_rooms).toEqual(['kitchen']);
  const match = play(
    repair,
    {...HEADER, type: 'status', character: 'c2', status: 'eliminated'},
    startPhase('map', 3),
  );
  expect(match.view.repaired_rooms).toEqual([]);
  expect(match.eliminated).toEqual([]);
  expect(match.view.characters[1]?.status).toBe('eliminated');
});

test('the answers stay until the next round', () => {
  const answers = [{character: 'c2', named: 'c3'}];
  const shown: ServerEvent = {...HEADER, type: 'answers', answers};
  expect(play(shown, startPhase('vote')).view.answers).toEqual(answers);
  expect(play(shown, startPhase('map', 3)).view.answers).toEqual([]);
});

test('a repair ends with the walk', () => {
  const asked: ServerEvent = {
    ...HEADER,
    type: 'room_repair',
    room_repair: {characters: ['c2'], ends_at_ms: null},
  };
  expect(getRepairStep(play(asked))).toBe('help');
  expect(play(asked, startPhase('vote')).view.room_repair).toBeNull();
});

test('the clock of a conversation ends with its phase', () => {
  const talk: ServerEvent = {...HEADER, type: 'encounter', ends_at_ms: 1000};
  expect(play(talk).view.encounter_ends_at_ms).toBe(1000);
  const match = play(talk, startPhase('vote', 2));
  expect(match.view.encounter_ends_at_ms).toBeNull();
});

test('only a view says which enemies are still looked for', () => {
  const votes: ServerEvent = {
    ...HEADER,
    type: 'votes',
    impostor: countVotes('c4', false),
    ai: countVotes('c3', true),
  };
  expect(play(votes).view.votes).toEqual(['impostor', 'ai']);
  const view = {...createView(75), votes: ['impostor' as const]};
  const match = play({...HEADER, type: 'view', view}, votes);
  expect(match.view.votes).toEqual(['impostor']);
  expect(match.votes?.ai?.is_right).toBe(true);
});

test('a view instead of the start of the result keeps the lost life', () => {
  const view = createView(75);
  const match = play(startPhase('vote'), {
    ...HEADER,
    type: 'view',
    view: {...view, phase: 'result', own: {...view.own, lives: 1}},
  });
  expect(match.livesBeforeVote).toBe(2);
});

test('a view tells who was eliminated, once', () => {
  const view = createView(75);
  const characters = view.characters.map((other) =>
    other.id === 'c2' ? {...other, status: 'eliminated' as const} : other,
  );
  const event: ServerEvent = {
    ...HEADER,
    type: 'view',
    view: {...view, characters},
  };
  expect(play(event, event).eliminated).toEqual(['c2']);
  expect(play(event, startPhase('map', 3), event).eliminated).toEqual([]);
});

test('a page that opens in a meeting leaves out the encounters', () => {
  const say = (text: string, room: Zone | null) => {
    return {character: 'c1', text, room, said_at_ms: 0};
  };
  const view = {
    ...createView(75),
    phase: 'meeting' as const,
    chat: [say('old', null), say('near', 'kitchen'), say('new', null)],
  };
  const match = openMatch(view, 0);
  expect(listLines(match, null).map(({text}) => text)).toEqual(['new']);
});

test('a prediction counts only when the group accuses that character', () => {
  const base = play();
  const votes: ServerEvent = {
    ...HEADER,
    type: 'votes',
    impostor: countVotes('c5', false),
    ai: null,
  };
  const guess = (prediction: string | null) =>
    applyEvent({...EMPTY_STATE, match: {...base, prediction}}, votes, NOW).match
      ?.hits;
  expect(guess('c5')).toBe(1);
  expect(guess('c4')).toBe(0);
  expect(guess(null)).toBe(0);
});

test('the lives before the vote stay to tell whether one was lost', () => {
  const {own} = createView(0);
  const match = play(startPhase('vote'), {
    ...HEADER,
    type: 'own',
    own: {...own, lives: 1},
  });
  expect(match.livesBeforeVote).toBe(2);
  expect(match.view.own.lives).toBe(1);
});

test('an event before the first view changes nothing', () => {
  expect(applyEvent(EMPTY_STATE, startPhase('map'), NOW)).toBe(EMPTY_STATE);
});

test('the time left never goes below zero', () => {
  expect(formatTime(75_000)).toBe('1:15');
  expect(formatTime(8_100)).toBe('0:09');
  expect(formatTime(-5)).toBe('0:00');
});
