/**
 * @file Write the short sounds of the game, note by note. They are made for
 * this game: do not copy a melody or a sound from anywhere.
 */

import {playNotes} from './audio.ts';
import type {Note} from './audio.ts';

const TAP: Note = {at: 0, tone: 7, seconds: 0.05, gain: 0.12, wave: 'square'};
const BELL: Note = {at: 0, tone: 0, seconds: 0.5, gain: 0.2, wave: 'triangle'};
const BUZZ: Note = {at: 0, tone: 0, seconds: 0.3, gain: 0.1, wave: 'sawtooth'};
const BEEP: Note = {at: 0, tone: 0, seconds: 0.14, gain: 0.1, wave: 'square'};

const CUES = {
  // Answer to the player. During a match, only with headphones.
  tap: [TAP],
  refuse: [
    {...BEEP, tone: -14},
    {...BEEP, at: 0.12, tone: -15},
  ],
  whisper: [
    {...BELL, tone: 10, seconds: 0.12, gain: 0.12},
    {...BELL, at: 0.07, tone: 5, seconds: 0.2, gain: 0.1},
  ],

  // Tell what happens in the waiting room.
  arrive: [
    {...BELL, tone: -2, seconds: 0.2},
    {...BELL, at: 0.1, tone: 5, seconds: 0.35},
  ],
  depart: [
    {...BELL, tone: 5, seconds: 0.2},
    {...BELL, at: 0.1, tone: -4, seconds: 0.35},
  ],
  ready: [{...BELL, tone: 8, slideTo: 10, seconds: 0.3}],

  // Tell what everybody hears at the same time in a match.
  round: [
    {...BELL, tone: -19, slideTo: -7, seconds: 0.7},
    {...BELL, at: 0.35, tone: 0, seconds: 0.6},
    {...BELL, at: 0.5, tone: 1, seconds: 0.9},
  ],
  meeting: [
    {...BEEP, tone: -2, seconds: 0.22},
    {...BEEP, at: 0.26, tone: 4, seconds: 0.22},
    {...BEEP, at: 0.52, tone: -2, seconds: 0.22},
    {...BELL, at: 0.78, tone: 4, seconds: 1},
  ],
  answers: [
    {...BEEP, tone: -7, seconds: 0.07},
    {...BEEP, at: 0.1, tone: -4, seconds: 0.07},
    {...BEEP, at: 0.2, tone: 0, seconds: 0.07},
    {...BELL, at: 0.32, tone: 5, seconds: 0.9},
  ],
  vote: [
    {...BELL, tone: -17, seconds: 0.5, gain: 0.4},
    {...BELL, at: 0.3, tone: -17, seconds: 0.5, gain: 0.4},
    {...BELL, at: 0.8, tone: -13, seconds: 1.2},
  ],
  message: [{...BELL, tone: 3, slideTo: 8, seconds: 0.12, gain: 0.14}],
  repair: [
    {...BEEP, tone: -5, seconds: 0.08},
    {...BEEP, at: 0.08, tone: -5, seconds: 0.08},
    {...BELL, at: 0.18, tone: 9, seconds: 0.5},
  ],
  sabotage: [
    {...BUZZ, tone: -9, slideTo: -21, seconds: 0.5},
    {...BUZZ, at: 0.45, tone: -8, slideTo: -20, seconds: 0.5},
    {...BUZZ, at: 0.9, tone: -10, slideTo: -28, seconds: 0.8},
  ],
  right: [
    {...BELL, tone: -7, seconds: 0.3},
    {...BELL, at: 0.14, tone: -1, seconds: 0.3},
    {...BELL, at: 0.28, tone: 2, seconds: 0.3},
    {...BELL, at: 0.42, tone: 11, seconds: 1},
  ],
  wrong: [
    {...BUZZ, tone: -10, seconds: 0.3},
    {...BUZZ, at: 0.3, tone: -11, slideTo: -18, seconds: 0.9},
  ],
  nobody: [
    {...BELL, tone: -9, seconds: 0.4},
    {...BELL, at: 0.35, tone: -9, seconds: 0.7},
  ],
  victory: [
    {...BELL, tone: -10, seconds: 0.4},
    {...BELL, at: 0.18, tone: -3, seconds: 0.4},
    {...BELL, at: 0.36, tone: 1, seconds: 0.4},
    {...BELL, at: 0.54, tone: -1, seconds: 0.4},
    {...BELL, at: 0.8, tone: 6, seconds: 1.6},
    {...BELL, at: 0.8, tone: -6, seconds: 1.6},
  ],
  defeat: [
    {...BELL, tone: -8, seconds: 0.6},
    {...BELL, at: 0.4, tone: -9, seconds: 0.6},
    {...BELL, at: 0.8, tone: -14, seconds: 0.6},
    {...BUZZ, at: 1.2, tone: -27, slideTo: -33, seconds: 2},
  ],
} satisfies Record<string, ReadonlyArray<Note>>;

/** Name each short sound. */
export type Cue = keyof typeof CUES;

/**
 * Play a short sound.
 * @param cue Which one.
 */
export function playCue(cue: Cue): void {
  playNotes(CUES[cue]);
}
