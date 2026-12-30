/**
 * @file Draw the time left of a phase.
 */

import type {ReactElement} from 'react';

import type {MatchState} from '../services/game.ts';
import {formatTime} from '../services/match.ts';
import {COUNTDOWN_MS, useNow} from './use_now.ts';

/**
 * Use the time left of the current phase, by the clock of the server.
 * @param match State of the match.
 * @return The time, as minutes and seconds.
 */
export function useTimeLeft(match: MatchState): string {
  const now = useNow(COUNTDOWN_MS);
  return formatTime(match.view.phase_ends_at_ms - now - match.clockOffsetMs);
}

/**
 * Draw the time left.
 * @return The clock.
 */
export function Clock({match}: {readonly match: MatchState}): ReactElement {
  return (
    <span className="clock" role="timer">
      {useTimeLeft(match)}
    </span>
  );
}
