/**
 * @file Play against the real server: HTTP for the waiting room, and a
 * WebSocket for everything that others can change.
 */

import * as backend from '../clients/backend.ts';
import {Connection} from '../clients/connection.ts';
import type {ActionBody, Ending} from '../clients/connection.ts';
import type {Language, LobbyView, Problem, Station} from '../protocol.ts';
import {applyEvent} from './apply_event.ts';
import {EMPTY_STATE} from './game.ts';
import type {Game, GameState} from './game.ts';

/** Forget the room, but not the station. */
const WITHOUT_ROOM = {
  link: 'open',
  lobby: null,
  match: null,
  inviteToken: null,
  closesAtMs: null,
} as const;

/** Ask the server and keep what it answers. */
export class OnlineGame implements Game {
  private state: GameState;
  private readonly listeners = new Set<() => void>();
  private readonly connection: Connection;
  /** Remember what is on its way, to ignore a button pressed twice. */
  private readonly pending = new Set<string>();
  private queue = Promise.resolve();
  private language: Language | null = null;

  /**
   * Create the game of a player without a seat.
   * @param station The station.
   */
  constructor(station: Station) {
    this.state = {...EMPTY_STATE, station};
    this.connection = new Connection({
      onOpen: () => {
        if (!this.language) return;
        this.connection.send({type: 'set_language', language: this.language});
      },
      onEvent: (event) => {
        const state = applyEvent(this.state, event, Date.now());
        this.change({...state, link: 'open'});
      },
      // Forget the notice: the server repeats it if it is still true.
      onLost: () => this.change({link: 'lost', closesAtMs: null}),
      onEnded: (ending) => this.end(ending),
    });
  }

  readonly getState: Game['getState'] = () => this.state;

  readonly subscribe: Game['subscribe'] = (listener) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /**
   * Recognize the seat of the cookie, if there is one.
   * @return Whether the player has a seat.
   * @throws {ApiError} If the server does not answer: nobody knows then whether
   *     there is a seat, so ask again.
   */
  async resume(): Promise<boolean> {
    try {
      this.enter(await backend.fetchLobby());
      return true;
    } catch (error) {
      const problem = readProblem(error);
      if (problem.code === 'unavailable') throw error;
      if (problem.code === 'match_started') {
        // Say that the player is coming back until the first event arrives.
        this.change({link: 'lost'});
        this.connection.open();
        return true;
      }
      // Say nothing to who is new, or comes back after the room closed. They may
      // have just opened the link of another room.
      const isExpected =
        problem.code === 'no_session' || problem.code === 'room_not_found';
      if (!isExpected) this.change({problem});
      return false;
    }
  }

  /** Stop listening to the server, without leaving the seat. */
  stop(): void {
    this.connection.close();
  }

  readonly createRoom: Game['createRoom'] = (name, language, options) =>
    this.request('enter', async () => {
      const body = {name, language, mode: 'group', options} as const;
      const {invite_token, lobby} = await backend.createRoom(body);
      this.enter(lobby, invite_token);
    });

  readonly joinRoom: Game['joinRoom'] = (name, language, key) =>
    this.request('enter', async () => {
      const body = {name, language, key};
      const {invite_token, lobby} = await backend.joinRoom(body);
      this.enter(lobby, invite_token);
    });

  readonly changeOptions: Game['changeOptions'] = (options) =>
    this.request('options', async () => {
      this.showLobby(await backend.changeOptions(options));
    });

  readonly sendInterview: Game['sendInterview'] = (answers) =>
    this.request('interview', async () => {
      const body = {answers, accepts_notice: true} as const;
      this.showLobby(await backend.sendInterview(body));
    });

  readonly start: Game['start'] = () =>
    this.request('start', backend.startMatch);

  readonly closeMatch: Game['closeMatch'] = () =>
    this.request('rematch', backend.requestRematch);

  readonly leave: Game['leave'] = () => {
    this.connection.close();
    this.change({...WITHOUT_ROOM, problem: null});
    // Go home without waiting: the server frees the seat later in any case.
    this.request('leave', backend.leaveRoom);
  };

  readonly reconnect: Game['reconnect'] = () => this.connection.open();

  readonly dismissProblem: Game['dismissProblem'] = () =>
    this.change({problem: null, wasClosed: false});

  readonly act: Game['act'] = (action: ActionBody) => {
    if (action.type === 'set_language') this.language = action.language;
    const {match} = this.state;
    // Forget the last rejection: it was about another action.
    if (match?.rejection) this.change({match: {...match, rejection: null}});
    this.connection.send(action);
  };

  /**
   * Change the state and tell the screens.
   * @param change What is different.
   */
  private change(change: Partial<GameState>): void {
    this.state = {...this.state, ...change};
    for (const listener of this.listeners) listener();
  }

  /**
   * Ask the server for something, after what was asked before.
   * @param name Name of the request, which is ignored while there is another
   *     one with that name.
   * @param task What to ask for.
   */
  private request(name: string, task: () => Promise<void>): void {
    if (this.pending.has(name)) return;
    this.pending.add(name);
    this.queue = this.queue.then(async () => {
      try {
        await task();
        this.change({problem: null});
      } catch (error) {
        // Say nothing to who has already left.
        if (name !== 'leave') this.change({problem: readProblem(error)});
      } finally {
        this.pending.delete(name);
      }
    });
  }

  /**
   * Take a seat and listen to the others.
   * @param lobby The waiting room.
   * @param inviteToken Token of the link, if the server gave it.
   */
  private enter(lobby: LobbyView, inviteToken: string | null = null): void {
    this.change({lobby, inviteToken, problem: null, wasClosed: false});
    this.connection.open();
  }

  /**
   * Show the waiting room of a response, unless the match has started or the
   * player has left in the meantime.
   * @param lobby The waiting room.
   */
  private showLobby(lobby: LobbyView): void {
    if (this.state.lobby && !this.state.match) this.change({lobby});
  }

  /**
   * Stop, because the connection will not come back alone.
   * @param ending Why.
   */
  private end(ending: Ending): void {
    if (ending === 'elsewhere') {
      this.change({link: 'elsewhere', closesAtMs: null});
      return;
    }
    if (ending === 'quiet') {
      this.change({...WITHOUT_ROOM, problem: null, wasClosed: true});
      return;
    }
    const problem = {code: 'no_session', quota: null} as const;
    this.change({...WITHOUT_ROOM, problem});
  }
}

/**
 * Read the explanation of a failed request.
 * @param error What was thrown.
 * @return The problem.
 */
function readProblem(error: unknown): Problem {
  if (error instanceof backend.ApiError) return error.problem;
  throw error;
}
