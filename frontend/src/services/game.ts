/**
 * @file Declare what the screens need from a match, whoever provides it: the
 * simulation of this browser or the real server.
 */

import type {ActionBody} from '../clients/connection.ts';
import type {
  ActionRejected,
  CharacterWalked,
  Language,
  LobbyView,
  MatchEnded,
  PlayerView,
  Problem,
  Room,
  RoomOptions,
  Station,
  VotesCounted,
} from '../protocol.ts';

export type {ActionBody};

/** Say whether the server is there, or this player plays in another place. */
export type Link = 'open' | 'lost' | 'elsewhere';

/** Hold what this browser knows about a match. */
export interface MatchState {
  readonly view: PlayerView;
  /** Add it to the clock of the browser to know the time of the server. */
  readonly clockOffsetMs: number;
  readonly walks: Readonly<Record<string, CharacterWalked>>;
  /** Count the lines of the chat that are older than this phase. */
  readonly oldLines: number;
  /** List who was eliminated and not announced yet in a meeting. */
  readonly eliminated: ReadonlyArray<string>;
  readonly sabotaged: Room | null;
  readonly livesBeforeVote: number;
  readonly votes: VotesCounted | null;
  readonly prediction: string | null;
  readonly hits: number;
  readonly rejection: ActionRejected | null;
  readonly ending: MatchEnded | null;
}

/** Hold everything that the screens draw. */
export interface GameState {
  readonly isSimulated: boolean;
  readonly link: Link;
  readonly station: Station | null;
  readonly inviteToken: string | null;
  readonly lobby: LobbyView | null;
  readonly match: MatchState | null;
  readonly problem: Problem | null;
  /** Hold when the room closes, by the clock of the browser, if it is quiet. */
  readonly closesAtMs: number | null;
  /** Say whether the last room closed because nobody did anything. */
  readonly wasClosed: boolean;
}

/** Ask for changes and tell when something changes. */
export interface Game {
  readonly getState: () => GameState;
  readonly subscribe: (listener: () => void) => () => void;
  readonly createRoom: (
    name: string,
    language: Language,
    options: RoomOptions,
  ) => void;
  readonly joinRoom: (name: string, language: Language, key: string) => void;
  readonly changeOptions: (options: RoomOptions) => void;
  readonly sendInterview: (answers: ReadonlyArray<string>) => void;
  readonly start: () => void;
  readonly leave: () => void;
  readonly act: (action: ActionBody) => void;
  readonly reconnect: () => void;
  readonly dismissProblem: () => void;
  /** Ask to go back to the waiting room after the end of a match. */
  readonly closeMatch: () => void;
}

/** Hold the state of a browser that has done nothing yet. */
export const EMPTY_STATE: GameState = {
  isSimulated: false,
  link: 'open',
  station: null,
  inviteToken: null,
  lobby: null,
  match: null,
  problem: null,
  closesAtMs: null,
  wasClosed: false,
};
