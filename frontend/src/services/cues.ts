/**
 * @file Play the short sounds of the game.
 */

import {playSound} from './audio.ts';
import type {Channel} from './audio.ts';
import type {Cue} from './recordings.ts';

/** Say when a short sound plays. */
export interface TimedCue {
  readonly cue: Cue;
  /** Wait this long, in seconds. */
  readonly at: number;
}

/**
 * Play a short sound.
 * @param cue Which one.
 */
export function playCue(cue: Cue): void {
  playSound(cue);
}

/**
 * Play short sounds, each at its moment.
 * @param cues The sounds.
 * @param wait Seconds to add to the wait of all of them.
 * @param channel Their way out.
 */
export function playTimedCues(
  cues: ReadonlyArray<TimedCue>,
  wait: number,
  channel: Channel = 'effects',
): void {
  for (const {cue, at} of cues) playSound(cue, at + wait, channel);
}
