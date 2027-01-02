/**
 * @file Choose what a match may sound like. Friends play in the same room, so
 * everybody hears every phone. A phone may only play what all the others play
 * at the same moment, and nothing here may read the secrets of the player.
 */

import type {Phase} from '../protocol.ts';
import type {MatchState} from './game.ts';
import type {Cue} from './recordings.ts';

/** Hold what every player of a match knows, and nothing else. */
export interface PublicMatch {
  readonly phase: Phase;
  readonly round: number;
  readonly rounds: number;
  readonly phaseEndsAtMs: number;
  /** Go from 0 to 1. */
  readonly progress: number;
  readonly repairedRooms: number;
  readonly sabotaged: string | null;
  /** Count the lines of the meeting, which everybody reads. */
  readonly meetingLines: number;
  readonly verdict: Cue | null;
  readonly outcome: Cue | null;
}

/**
 * Choose how the result of the votes sounds.
 * @param match State of the match.
 * @return The sound, or null before the result.
 */
function chooseVerdict({votes}: MatchState): Cue | null {
  if (!votes) return null;
  const tallies = [votes.impostor, votes.ai];
  if (tallies.some((tally) => tally?.is_right === true)) return 'right';
  return tallies.some((tally) => tally?.is_right === false)
    ? 'wrong'
    : 'nobody';
}

/**
 * Take from a match only what every player knows. A message in a room is left
 * out: two phones that sound together would tell who was with whom, and so who
 * eliminated somebody.
 * @param match State of the match.
 * @return The public part.
 */
export function readPublicMatch(match: MatchState): PublicMatch {
  const {view, ending} = match;
  let outcome: Cue | null = null;
  if (ending) outcome = ending.crew_has_won ? 'victory' : 'defeat';
  return {
    phase: view.phase,
    round: view.round,
    rounds: view.rounds,
    phaseEndsAtMs: view.phase_ends_at_ms,
    progress: Math.min(1, view.repairs / view.repairs_goal),
    repairedRooms: view.repaired_rooms.length,
    sabotaged: match.sabotaged,
    meetingLines: view.chat.filter(({room}) => room === null).length,
    verdict: chooseVerdict(match),
    outcome,
  };
}

/**
 * List the sounds of a change.
 * @param before What everybody knew, or null when the match has just opened.
 * @param after What everybody knows now.
 * @return The sounds.
 */
export function listCues(
  before: PublicMatch | null,
  after: PublicMatch,
): ReadonlyArray<Cue> {
  if (!before) {
    return after.phase === 'map' && after.round === 1 ? ['round'] : [];
  }
  if (after.outcome) return before.outcome ? [] : [after.outcome];
  const cues: Cue[] = [];
  if (after.verdict && !before.verdict) cues.push(after.verdict);
  if (before.phase !== after.phase || before.round !== after.round) {
    if (after.phase === 'map') cues.push('round');
    if (after.phase === 'topic') cues.push('meeting');
    if (after.phase === 'meeting') {
      // Play one bell only when the match has no topics.
      cues.push(before.phase === 'topic' ? 'answers' : 'meeting');
    }
    if (after.phase === 'vote') cues.push('vote');
    return cues;
  }
  if (after.sabotaged && !before.sabotaged) cues.push('sabotage');
  if (after.repairedRooms > before.repairedRooms) cues.push('repair');
  if (after.phase === 'meeting' && after.meetingLines > before.meetingLines) {
    cues.push('message');
  }
  return cues;
}
