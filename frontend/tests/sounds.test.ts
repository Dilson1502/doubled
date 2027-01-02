/**
 * @file Test what a match sounds like. The friends hear each other's phones, so
 * no secret may change what one of them plays.
 */

import {existsSync} from 'node:fs';

import {expect, test} from 'vitest';

import type {ChatLine, Secrets} from '../src/protocol.ts';
import {openMatch} from '../src/services/apply_event.ts';
import type {MatchState} from '../src/services/game.ts';
import {
  chooseTrack,
  listCountdown,
  listFootsteps,
} from '../src/services/music.ts';
import {listCues, readPublicMatch} from '../src/services/public_match.ts';
import {CUES, TRACKS} from '../src/services/recordings.ts';
import {createView} from '../src/simulation/scenes.ts';

const NOW = 1_800_000_000_000;
const SECRETS: ReadonlyArray<Partial<Secrets>> = [
  {role: 'impostor', can_act: true, impostor: 'c1'},
  {standing: 'replaced', can_vote: false, ais: ['c1']},
  {standing: 'eliminated', can_vote: false, impostor: 'c2', ais: ['c3']},
  {standing: 'expelled', can_vote: false},
  {lives: 0, can_vote: false},
];

/**
 * Create a match in the middle of a phase.
 * @param own What is different in the secrets of the player.
 * @param change What is different in the match.
 * @return The match.
 */
function createMatch(
  own: Partial<Secrets> = {},
  change: Partial<MatchState> = {},
): MatchState {
  const view = {...createView(60, own), phase_ends_at_ms: NOW + 60_000};
  return {...openMatch(view, view.now_ms), ...change};
}

/**
 * Change the view of a match.
 * @param match The match.
 * @param change What is different.
 * @return The new match.
 */
function changeView(
  match: MatchState,
  change: Partial<MatchState['view']>,
): MatchState {
  return {...match, view: {...match.view, ...change}};
}

/**
 * List what sounds when a match changes.
 * @param before The match before.
 * @param after The match after.
 * @return The sounds.
 */
function listHeard(
  before: MatchState,
  after: MatchState,
): ReadonlyArray<string> {
  return listCues(readPublicMatch(before), readPublicMatch(after));
}

/**
 * Write a line of the chat.
 * @param room Where, or null in a meeting.
 * @param character Who says it.
 * @return The line.
 */
function writeLine(room: ChatLine['room'], character = 'c2'): ChatLine {
  return {character, text: 'hola', room, said_at_ms: NOW};
}

test.each(SECRETS)('nothing sounds when a secret changes: %o', (own) => {
  expect(listHeard(createMatch(), createMatch(own))).toEqual([]);
});

test.each(SECRETS)('the music is the same for everybody: %o', (own) => {
  const listen = (match: MatchState) => {
    const known = readPublicMatch(match);
    return [chooseTrack(known), listCountdown(known, NOW, NOW + 60_000)];
  };
  expect(listen(createMatch(own))).toEqual(listen(createMatch()));
});

test('a secret elimination makes no sound until the meeting', () => {
  const before = createMatch();
  const characters = before.view.characters.map((other) =>
    other.id === 'c2' ? {...other, status: 'eliminated' as const} : other,
  );
  const after = {...changeView(before, {characters}), eliminated: ['c2']};
  expect(listHeard(before, after)).toEqual([]);
});

test('a different topic, an answer or a repair makes no sound', () => {
  const before = changeView(createMatch(), {phase: 'topic'});
  const other = createMatch({
    topic: 'forget_birthday',
    has_other_topic: true,
    topic_answer: 'c2',
  });
  const after = changeView(other, {
    phase: 'topic',
    room_repair: {characters: ['c2'], ends_at_ms: null},
  });
  expect(listHeard(before, after)).toEqual([]);
});

test('a message in a room makes no sound', () => {
  const before = createMatch();
  const after = changeView(before, {chat: [writeLine('kitchen')]});
  expect(listHeard(before, after)).toEqual([]);
});

test.each(['c1', 'c2'])('a message of %s sounds in the meeting', (author) => {
  const before = changeView(createMatch(), {phase: 'meeting'});
  const after = changeView(before, {chat: [writeLine(null, author)]});
  expect(listHeard(before, after)).toEqual(['message']);
});

test('a page that sees the old messages does not sound', () => {
  const before = changeView(createMatch(), {phase: 'meeting'});
  const after = changeView(before, {chat: [writeLine('kitchen')]});
  expect(listHeard(before, after)).toEqual([]);
});

test('each phase has its sound', () => {
  const map = createMatch();
  const topic = changeView(map, {phase: 'topic'});
  const meeting = changeView(map, {phase: 'meeting'});
  const vote = changeView(map, {phase: 'vote'});
  expect(listHeard(map, topic)).toEqual(['meeting']);
  expect(listHeard(topic, meeting)).toEqual(['answers']);
  expect(listHeard(map, meeting)).toEqual(['meeting']);
  expect(listHeard(meeting, vote)).toEqual(['vote']);
  expect(listHeard(vote, changeView(map, {round: 3}))).toEqual(['round']);
});

test('the repairs and the sabotages sound for everybody', () => {
  const before = createMatch();
  const repaired = changeView(before, {repaired_rooms: ['kitchen']});
  expect(listHeard(before, repaired)).toEqual(['repair']);
  const sabotaged = {...before, sabotaged: 'kitchen' as const};
  expect(listHeard(before, sabotaged)).toEqual(['sabotage']);
});

test.each([
  [true, 'right'],
  [false, 'wrong'],
  [null, 'nobody'],
])('a result that is right=%s sounds like %s', (isRight, cue) => {
  const before = changeView(createMatch(), {phase: 'result'});
  const tally = {votes: {}, nobody: 0, accused: null, is_right: isRight};
  const event = {v: 1, gen: 1, n: 1, type: 'votes'} as const;
  const votes = {...event, impostor: tally, ai: null};
  expect(listHeard(before, {...before, votes})).toEqual([cue]);
});

test('the end of the match stops the music', () => {
  const ending = {
    v: 1,
    gen: 1,
    n: 1,
    type: 'ended',
    crew_has_won: true,
    enemies: [],
    topics: [],
  } as const;
  const after = createMatch({}, {ending});
  expect(listHeard(createMatch(), after)).toEqual(['victory']);
  expect(listHeard(after, after)).toEqual([]);
  expect(chooseTrack(readPublicMatch(after))).toBeNull();
  expect(listCountdown(readPublicMatch(after), NOW, NOW + 60_000)).toEqual([]);
});

test('the music is calm until the players meet', () => {
  const choose = (phase: MatchState['view']['phase']) =>
    chooseTrack(readPublicMatch(changeView(createMatch(), {phase})));
  expect(chooseTrack(null)).toBe('calm');
  expect(choose('map')).toBe('calm');
  expect(choose('topic')).toBe('tense');
  expect(choose('meeting')).toBe('tense');
  expect(choose('vote')).toBe('tense');
});

test('the last seconds of a phase sound once each', () => {
  const match = readPublicMatch(createMatch());
  const whole = listCountdown(match, NOW + 50_000, NOW + 60_000);
  expect(whole.map(({at}) => at)).toEqual([5, 6, 7, 8, 9]);
  expect(whole.at(-1)?.cue).toBe('tock');
  const pieces = Array.from({length: 600}, (_, i) =>
    listCountdown(match, NOW + i * 100, NOW + (i + 1) * 100),
  ).flat();
  expect(pieces.length).toBe(whole.length);
});

test.each([...CUES, ...Object.keys(TRACKS)])('%s is recorded', (name) => {
  expect(existsSync(`public/sound/${name}.mp3`)).toBe(true);
});

test('a walk has a footstep per tile', () => {
  const walk = {
    v: 1,
    gen: 1,
    n: 1,
    type: 'walked',
    character: 'c1',
    path: [
      {x: 1, y: 1},
      {x: 1, y: 2},
      {x: 1, y: 3},
    ],
    started_at_ms: NOW,
    step_ms: 250,
  } as const;
  const steps = listFootsteps(walk, NOW, NOW + 1000);
  expect(steps.map(({at}) => at)).toEqual([0.25, 0.5]);
});
