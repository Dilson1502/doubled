/**
 * @file Apply the events of the server to what this browser knows. It decides
 * nothing: it only keeps what the server said.
 */

import type {
  PhaseStarted,
  PlayerView,
  Position,
  ServerEvent,
  StatusChanged,
  Tally,
  VotesCounted,
} from '../protocol.ts';
import type {GameState, MatchState} from './game.ts';

/**
 * Create what the browser knows after receiving a whole view.
 * @param view The view.
 * @param receivedAt Time of the browser, in milliseconds.
 * @param previous What it knew before, or null.
 * @return The new state of the match.
 */
export function openMatch(
  view: PlayerView,
  receivedAt: number,
  previous: MatchState | null = null,
): MatchState {
  // Keep the predictions when the same match comes back.
  const isSame = previous?.view.own.character === view.own.character;
  return {
    view,
    clockOffsetMs: view.now_ms - receivedAt,
    walks: {},
    oldLines: 0,
    eliminated: [],
    sabotaged: null,
    livesBeforeVote: view.own.lives,
    votes: null,
    prediction: isSame ? previous.prediction : null,
    hits: isSame ? previous.hits : 0,
    rejection: null,
    ending: null,
  };
}

/**
 * Place a character, or take it out of sight.
 * @param positions Characters in sight.
 * @param character Identifier of the character.
 * @param position Its place, or null when it is out of sight.
 * @return The characters in sight.
 */
function placeCharacter(
  positions: ReadonlyArray<Position>,
  character: string,
  position: Position | null,
): ReadonlyArray<Position> {
  const others = positions.filter((other) => other.character !== character);
  return position ? [...others, position] : others;
}

/**
 * Forget the walk of a character.
 * @param walks Walks by character.
 * @param character Identifier of the character.
 * @return The other walks.
 */
function forgetWalk(
  walks: MatchState['walks'],
  character: string,
): MatchState['walks'] {
  return Object.fromEntries(
    Object.entries(walks).filter(([id]) => id !== character),
  );
}

/**
 * Start a phase and clean what belonged to the one before.
 * @param match State of the match.
 * @param event The event.
 * @return The new state.
 */
function startPhase(match: MatchState, event: PhaseStarted): MatchState {
  const isNewRound = event.phase === 'map';
  return {
    ...match,
    view: {
      ...match.view,
      phase: event.phase,
      round: event.round,
      phase_ends_at_ms: event.ends_at_ms,
      repaired_rooms: isNewRound ? [] : match.view.repaired_rooms,
    },
    oldLines: match.view.chat.length,
    eliminated: isNewRound ? [] : match.eliminated,
    sabotaged: null,
    livesBeforeVote:
      event.phase === 'vote' ? match.view.own.lives : match.livesBeforeVote,
    votes: event.phase === 'result' ? match.votes : null,
    rejection: null,
  };
}

/**
 * Keep the result of the votes and check the prediction of this player.
 * @param match State of the match.
 * @param event The event.
 * @return The new state.
 */
function countVotes(match: MatchState, event: VotesCounted): MatchState {
  const isAccused = (tally: Tally | null) =>
    match.prediction !== null && tally?.accused === match.prediction;
  const isHit = isAccused(event.impostor) || isAccused(event.ai);
  return {
    ...match,
    view: {
      ...match.view,
      votes: match.view.votes.filter((role) => !event[role]?.is_right),
    },
    votes: event,
    hits: match.hits + (isHit ? 1 : 0),
    prediction: null,
  };
}

/**
 * Change the status of a character.
 * @param match State of the match.
 * @param event The event.
 * @return The new state.
 */
function changeStatus(match: MatchState, event: StatusChanged): MatchState {
  const {characters} = match.view;
  return {
    ...match,
    view: {
      ...match.view,
      characters: characters.map((other) =>
        other.id === event.character ? {...other, status: event.status} : other,
      ),
    },
    eliminated:
      event.status === 'eliminated'
        ? [...match.eliminated, event.character]
        : match.eliminated,
  };
}

/**
 * Apply an event to a match that has already started.
 * @param match State of the match.
 * @param event The event.
 * @return The new state.
 */
function applyToMatch(match: MatchState, event: ServerEvent): MatchState {
  const {view} = match;
  switch (event.type) {
    case 'phase':
      return startPhase(match, event);
    case 'walked': {
      const tile = event.path.at(-1);
      if (!tile) return match;
      const {character} = event;
      const place = {character, tile};
      return {
        ...match,
        view: {
          ...view,
          positions: placeCharacter(view.positions, character, place),
        },
        walks: {...match.walks, [character]: event},
      };
    }
    case 'appeared':
    case 'vanished': {
      const position = event.type === 'appeared' ? event.position : null;
      const character =
        event.type === 'appeared' ? event.position.character : event.character;
      return {
        ...match,
        view: {
          ...view,
          positions: placeCharacter(view.positions, character, position),
        },
        walks: forgetWalk(match.walks, character),
      };
    }
    case 'spoke':
      return {...match, view: {...view, chat: [...view.chat, event.line]}};
    case 'repairs':
      return {
        ...match,
        view: {
          ...view,
          repairs: event.repairs,
          clue: event.clue,
          repaired_rooms:
            event.cause === 'repair'
              ? [...view.repaired_rooms, event.room]
              : view.repaired_rooms,
        },
        sabotaged: event.cause === 'sabotage' ? event.room : match.sabotaged,
      };
    case 'status':
      return changeStatus(match, event);
    case 'own':
      return {...match, view: {...view, own: event.own}};
    case 'votes':
      return countVotes(match, event);
    case 'ended':
      return {...match, ending: event};
    case 'rejected':
      return {...match, rejection: event};
    default:
      return match;
  }
}

/**
 * Apply an event of the server.
 * @param state What the browser knows.
 * @param event The event.
 * @param receivedAt Time of the browser, in milliseconds.
 * @return The new state.
 */
export function applyEvent(
  state: GameState,
  event: ServerEvent,
  receivedAt: number,
): GameState {
  if (event.type === 'lobby') return {...state, lobby: event.lobby};
  if (event.type === 'view') {
    return {...state, match: openMatch(event.view, receivedAt, state.match)};
  }
  if (!state.match) return state;
  return {...state, match: applyToMatch(state.match, event)};
}
