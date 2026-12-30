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
  return useTimeUntil(match, match.view.phase_ends_at_ms);
}

/**
 * Use the time until a moment of the server.
 * @param match State of the match.
 * @param momentMs The moment, in milliseconds since 1970.
 * @return The time, as minutes and seconds.
 */
export function useTimeUntil(match: MatchState, momentMs: number): string {
  const now = useNow(COUNTDOWN_MS);
  return formatTime(momentMs - now - match.clockOffsetMs);
}

interface Props {
  readonly match: MatchState;
  /** Count until this moment, instead of the end of the phase. */
  readonly until?: number | null;
}

/**
 * Draw the time left.
 * @return The clock.
 */
export function Clock({match, until = null}: Props): ReactElement {
  return (
    <span className="clock" role="timer">
      {useTimeUntil(match, until ?? match.view.phase_ends_at_ms)}
    </span>
  );
}
