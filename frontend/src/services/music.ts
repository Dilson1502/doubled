/**
 * @file Compose the music of a match while it plays. The code invents it from
 * the clock of the server and from what every player knows, so all the phones
 * of a room play the same notes together, and none of them tells a secret.
 */

import type {CharacterWalked, Phase} from '../protocol.ts';
import type {Note} from './audio.ts';
import type {PublicMatch} from './public_match.ts';

const SECOND_MS = 1000;
/** Separate two steps of the music, in milliseconds. */
const STEP_MS = 300;
const STEPS_PER_BAR = 16;
const OCTAVE = 12;
const COUNTDOWN_S = 5;
const LAST_SECOND_TONE = 7;

/** List the semitones that the music may use, above its lowest note. */
const SCALE = Object.values({a: 0, b: 1, c: 3, d: 5, e: 7, f: 8, g: 10});
// Stay high enough for the speaker of a phone.
const LOWEST = -19;
const FIFTH = 7;
const PLUCK_OCTAVES = 2;

const PAD: Note = {
  at: 0,
  tone: 0,
  seconds: 5.4,
  gain: 0.11,
  wave: 'triangle',
  attack: 1.6,
};
const BASS: Note = {
  at: 0,
  tone: 0,
  seconds: 0.35,
  gain: 0.28,
  wave: 'triangle',
};
const PLUCK: Note = {at: 0, tone: 0, seconds: 0.6, gain: 0.09, wave: 'sine'};
const TICK: Note = {at: 0, tone: 2, seconds: 0.06, gain: 0.1, wave: 'square'};
const FOOTSTEP: Note = {
  at: 0,
  tone: -14,
  slideTo: -26,
  seconds: 0.07,
  gain: 0.3,
  wave: 'triangle',
};

/** Set how many steps go between two beats, and how many notes fall on them. */
const MOODS: Readonly<Record<Phase, {pulse: number; density: number}>> = {
  map: {pulse: 8, density: 0.12},
  topic: {pulse: 4, density: 0.02},
  meeting: {pulse: 4, density: 0.05},
  vote: {pulse: 2, density: 0},
  result: {pulse: 16, density: 0.04},
  reveal: {pulse: 16, density: 0.04},
};
const CALM = {pulse: 16, density: 0.14};
/** Add these notes when all the repairs are done, or in the last round. */
const MORE_WITH_REPAIRS = 0.25;
const MORE_WITH_ROUNDS = 0.1;

const MIX = {first: 0x45d9f3b, second: 0x119de1f3, shift: 15, seed: 7919};
const UINT32 = 0x100000000;

/**
 * Compute a number that looks random but is the same in every phone.
 * @param step Step of the music.
 * @param seed Tell apart the numbers of the same step.
 * @return A number from 0 to 1, without reaching it.
 */
function computeChance(step: number, seed: number): number {
  let value = Math.imul((step | 0) + seed * MIX.seed, MIX.first);
  value = Math.imul(value ^ (value >>> MIX.shift), MIX.second);
  value ^= value >>> MIX.shift;
  return (value >>> 0) / UINT32;
}

/**
 * Pick a note of the scale.
 * @param chance A number from 0 to 1.
 * @return Its semitones above the lowest note.
 */
function pickTone(chance: number): number {
  return SCALE[Math.floor(chance * SCALE.length)] ?? 0;
}

/**
 * Compose what sounds at one step.
 * @param match What everybody knows, or null outside of a match.
 * @param step The step, counted from 1970.
 * @return The notes, which start together.
 */
function composeStep(match: PublicMatch | null, step: number): Note[] {
  const {pulse, density} = match ? MOODS[match.phase] : CALM;
  const notes: Note[] = [];
  const place = step % STEPS_PER_BAR;
  const root = LOWEST + pickTone(computeChance(step - place, 1));
  if (place === 0) {
    notes.push(
      {...PAD, tone: root + OCTAVE},
      {...PAD, tone: root + OCTAVE + FIFTH},
    );
  }
  if (place % pulse === 0) notes.push({...BASS, tone: root});
  let chance = density;
  if (match && density > 0) {
    chance +=
      match.progress * MORE_WITH_REPAIRS +
      (match.round / match.rounds) * MORE_WITH_ROUNDS;
  }
  if (computeChance(step, 2) < chance) {
    const octave = Math.floor(computeChance(step, STEPS_PER_BAR) * 2);
    const tone = LOWEST + (PLUCK_OCTAVES + octave) * OCTAVE;
    notes.push({...PLUCK, tone: tone + pickTone(computeChance(step, OCTAVE))});
  }
  return notes;
}

/**
 * Compose the music between two moments, with a beep for each of the last
 * seconds of a phase.
 * @param match What everybody knows, or null for the calm music that sounds
 *     outside of a match.
 * @param fromMs First moment, by the clock of the server.
 * @param toMs Last moment, which is left for the next call.
 * @return The notes. Their wait counts from the first moment.
 */
export function composeMusic(
  match: PublicMatch | null,
  fromMs: number,
  toMs: number,
): Note[] {
  if (match?.outcome) return [];
  const notes: Note[] = [];
  const last = Math.ceil(toMs / STEP_MS);
  for (let step = Math.ceil(fromMs / STEP_MS); step < last; step++) {
    const at = (step * STEP_MS - fromMs) / SECOND_MS;
    notes.push(...composeStep(match, step).map((note) => ({...note, at})));
  }
  if (!match || match.phase === 'result' || match.phase === 'reveal') {
    return notes;
  }
  for (let left = COUNTDOWN_S; left > 0; left--) {
    const moment = match.phaseEndsAtMs - left * SECOND_MS;
    if (moment < fromMs || moment >= toMs) continue;
    const tone = left === 1 ? LAST_SECOND_TONE : TICK.tone;
    notes.push({...TICK, tone, at: (moment - fromMs) / SECOND_MS});
  }
  return notes;
}

/**
 * Compose the steps of a character that walks. Play them only to its player.
 * @param walk The walk.
 * @param fromMs First moment, by the clock of the server.
 * @param toMs Last moment, which is left for the next call.
 * @return The notes. Their wait counts from the first moment.
 */
export function composeFootsteps(
  walk: CharacterWalked,
  fromMs: number,
  toMs: number,
): Note[] {
  return walk.path.slice(1).flatMap((_, i) => {
    const moment = walk.started_at_ms + (i + 1) * walk.step_ms;
    if (moment < fromMs || moment >= toMs) return [];
    return [{...FOOTSTEP, at: (moment - fromMs) / SECOND_MS}];
  });
}
