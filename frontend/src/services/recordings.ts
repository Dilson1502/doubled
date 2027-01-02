/**
 * @file List the recorded sounds of the game. `scripts/record_sounds.py` makes
 * a file for each name, in `public/sound`, from notes written for this game.
 */

/** List the short sounds. */
export const CUES = [
  // Answer to the player. During a match, only with headphones.
  'tap',
  'refuse',
  'whisper',
  'step',
  // Tell what happens in the waiting room.
  'arrive',
  'depart',
  'ready',
  // Tell what everybody hears at the same time in a match.
  'round',
  'meeting',
  'answers',
  'vote',
  'message',
  'repair',
  'sabotage',
  'right',
  'wrong',
  'nobody',
  'victory',
  'defeat',
  'tick',
  'tock',
] as const;

/** Name each short sound. */
export type Cue = (typeof CUES)[number];

const MINUTE_S = 60;
/** Count the beats of each piece of music: 8 bars of 4. */
const BEATS = 32;
const CALM_TEMPO = 112;
const TENSE_TEMPO = 132;

/** Give the seconds after which each piece of music repeats. */
export const TRACKS = {
  calm: (BEATS * MINUTE_S) / CALM_TEMPO,
  tense: (BEATS * MINUTE_S) / TENSE_TEMPO,
} as const;

/** Name each piece of music. */
export type Track = keyof typeof TRACKS;
