/**
 * @file Choose the music of a match from what every player knows, and time what
 * goes with it by the clock of the server. So all the phones of a room play the
 * same together, and none of them tells a secret.
 */

import type {CharacterWalked, Phase} from '../protocol.ts';
import type {TimedCue} from './cues.ts';
import type {PublicMatch} from './public_match.ts';
import type {Track} from './recordings.ts';

const SECOND_MS = 1000;
const COUNTDOWN_S = 5;

const MOODS: Readonly<Record<Phase, Track>> = {
  map: 'calm',
  topic: 'tense',
  meeting: 'tense',
  vote: 'tense',
  result: 'calm',
  reveal: 'calm',
};

/**
 * Choose the music.
 * @param match What everybody knows, or null outside of a match.
 * @return The music, or null to leave the end of a match in silence.
 */
export function chooseTrack(match: PublicMatch | null): Track | null {
  if (!match) return 'calm';
  return match.outcome ? null : MOODS[match.phase];
}

/**
 * List the sounds of the last seconds of a phase.
 * @param match What everybody knows.
 * @param fromMs First moment, by the clock of the server.
 * @param toMs Last moment, which is left for the next call.
 * @return The sounds. Their wait counts from the first moment.
 */
export function listCountdown(
  match: PublicMatch,
  fromMs: number,
  toMs: number,
): TimedCue[] {
  const {phase, outcome, phaseEndsAtMs} = match;
  if (outcome || phase === 'result' || phase === 'reveal') return [];
  const cues: TimedCue[] = [];
  for (let left = COUNTDOWN_S; left > 0; left--) {
    const moment = phaseEndsAtMs - left * SECOND_MS;
    if (moment < fromMs || moment >= toMs) continue;
    const cue = left === 1 ? 'tock' : 'tick';
    cues.push({cue, at: (moment - fromMs) / SECOND_MS});
  }
  return cues;
}

/**
 * List the steps of a character that walks. Play them only to its player.
 * @param walk The walk.
 * @param fromMs First moment, by the clock of the server.
 * @param toMs Last moment, which is left for the next call.
 * @return The sounds. Their wait counts from the first moment.
 */
export function listFootsteps(
  walk: CharacterWalked,
  fromMs: number,
  toMs: number,
): TimedCue[] {
  return walk.path.slice(1).flatMap((_, i) => {
    const moment = walk.started_at_ms + (i + 1) * walk.step_ms;
    if (moment < fromMs || moment >= toMs) return [];
    return [{cue: 'step', at: (moment - fromMs) / SECOND_MS} as const];
  });
}
