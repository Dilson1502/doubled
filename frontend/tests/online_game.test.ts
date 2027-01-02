/**
 * @file Test the game over the real server, with an invented server.
 */

import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import type {LobbyView, ServerEvent} from '../src/protocol.ts';
import {OnlineGame} from '../src/services/online_game.ts';
import {createLobby, createView} from '../src/simulation/scenes.ts';
import {STATION} from './station.ts';

const HEADER = {v: 1, gen: 1, n: 1} as const;
const LOBBY: LobbyView = createLobby();
const NO_SEAT = 4001;
const ELSEWHERE = 4002;
const QUIET = 4003;
const RESTART = 1012;

/** Pretend to be the WebSocket of the browser. */
class FakeSocket {
  static readonly OPEN = 1;
  static all: FakeSocket[] = [];
  readyState = 0;
  sent: string[] = [];
  isClosed = false;
  onopen: (() => void) | null = null;
  onmessage: ((message: {data: string}) => void) | null = null;
  onclose: ((event: {code: number}) => void) | null = null;

  readonly url: URL;

  /**
   * Remember the socket.
   * @param url Its address.
   */
  constructor(url: URL) {
    this.url = url;
    FakeSocket.all.push(this);
  }

  /**
   * Keep what the page sends.
   * @param text The message.
   */
  send(text: string): void {
    this.sent.push(text);
  }

  /** Close it from the page. */
  close(): void {
    this.isClosed = true;
  }

  /** Accept the connection. */
  accept(): void {
    this.readyState = 1;
    this.onopen?.();
  }

  /**
   * Send an event to the page.
   * @param event The event.
   */
  bring(event: ServerEvent): void {
    this.onmessage?.({data: JSON.stringify(event)});
  }

  /**
   * Close it from the server.
   * @param code Closing code.
   */
  drop(code: number): void {
    this.readyState = 3;
    this.onclose?.({code});
  }
}

type Answer = [status: number, body?: unknown];
let answers: Record<string, Answer>;
let requests: Array<{path: string; body: unknown}>;

beforeEach(() => {
  vi.useFakeTimers();
  FakeSocket.all = [];
  requests = [];
  answers = {
    'POST rooms': [200, {invite_token: 'token', lobby: LOBBY}],
    'POST rooms/join': [200, {invite_token: 'token', lobby: LOBBY}],
    'GET rooms/current': [401, {code: 'no_session', quota: null}],
    'POST rooms/current/start': [204],
    'POST rooms/current/rematch': [204],
    'DELETE rooms/current/seat': [204],
  };
  vi.stubGlobal('WebSocket', FakeSocket);
  vi.stubGlobal('fetch', async (url: string, options: RequestInit) => {
    const path = `${options.method ?? 'GET'} ${url.replace('/api/v1/', '')}`;
    const text = options.body as string | undefined;
    requests.push({path, body: text ? JSON.parse(text) : null});
    const [status, body] = answers[path] ?? [500];
    return new Response(body ? JSON.stringify(body) : null, {status});
  });
});
afterEach(() => vi.useRealTimers());

/**
 * Get the last WebSocket that the page opened.
 * @return The socket.
 */
function getSocket(): FakeSocket {
  const socket = FakeSocket.all.at(-1);
  if (!socket) throw new Error('There is no socket');
  return socket;
}

/** Wait for the requests on their way. */
async function wait(): Promise<void> {
  await vi.advanceTimersByTimeAsync(0);
}

/**
 * Create a game with a seat and an open connection.
 * @return The game.
 */
async function openRoom(): Promise<OnlineGame> {
  const game = new OnlineGame(STATION);
  game.createRoom('Ana', 'es', {lives: 2, ais: 1});
  await wait();
  getSocket().accept();
  getSocket().bring({...HEADER, type: 'lobby', lobby: LOBBY});
  return game;
}

/**
 * Start the match of a game.
 * @return The game.
 */
async function play(): Promise<OnlineGame> {
  const game = await openRoom();
  getSocket().bring({...HEADER, type: 'view', view: createView(75)});
  return game;
}

test('a new room shows its seats and listens to the others', async () => {
  const game = await openRoom();
  expect(requests[0]?.body).toEqual({
    name: 'Ana',
    language: 'es',
    mode: 'group',
    options: {lives: 2, ais: 1},
  });
  expect(game.getState().inviteToken).toBe('token');
  expect(getSocket().url.href).toBe('ws://localhost:3000/api/v1/play');
  const lobby = {...LOBBY, seats: LOBBY.seats.slice(0, 2)};
  getSocket().bring({...HEADER, type: 'lobby', lobby});
  expect(game.getState().lobby?.seats).toHaveLength(2);
});

test('a problem of the server reaches the screen', async () => {
  const quota = {reason: 'day', max_ais: 0, retry_at_ms: 1};
  answers['POST rooms/current/start'] = [409, {code: 'ai_quota', quota}];
  const game = await openRoom();
  game.start();
  await wait();
  expect(game.getState().problem).toEqual({code: 'ai_quota', quota});
});

test('an answer without explanation is a server that is down', async () => {
  answers['POST rooms/join'] = [502];
  const game = new OnlineGame(STATION);
  game.joinRoom('Ana', 'es', 'K7QX');
  await wait();
  expect(game.getState().problem?.code).toBe('unavailable');
  expect(FakeSocket.all).toHaveLength(0);
});

test('a button pressed twice asks once', async () => {
  const game = await openRoom();
  game.start();
  game.start();
  await wait();
  const starts = requests.filter(({path}) => path.endsWith('start'));
  expect(starts).toHaveLength(1);
});

test('playing without AI changes the options before starting', async () => {
  answers['PUT rooms/current/options'] = [200, LOBBY];
  const game = await openRoom();
  game.changeOptions({lives: 2, ais: 0});
  game.start();
  await wait();
  expect(requests.slice(-2).map(({path}) => path)).toEqual([
    'PUT rooms/current/options',
    'POST rooms/current/start',
  ]);
});

test('the actions carry a version and a different identifier', async () => {
  const game = await play();
  game.act({type: 'repair'});
  game.act({type: 'talk', text: 'hi'});
  const sent = getSocket().sent.map((text) => JSON.parse(text));
  expect(sent[0]).toMatchObject({v: 1, type: 'repair'});
  expect(sent[1]).toMatchObject({v: 1, type: 'talk', text: 'hi'});
  expect(sent[0].id).not.toBe(sent[1].id);
});

test('the page says every 10 seconds that it is still there', async () => {
  await play();
  vi.advanceTimersByTime(30_000);
  expect(getSocket().sent).toHaveLength(3);
});

test('a lost connection comes back, waiting longer each time', async () => {
  const game = await play();
  game.act({type: 'set_language', language: 'en'});
  getSocket().drop(RESTART);
  expect(game.getState().link).toBe('lost');
  expect(game.getState().match).not.toBeNull();
  for (const delay of [500, 1000, 2000, 4000, 5000, 5000]) {
    const count = FakeSocket.all.length;
    vi.advanceTimersByTime(delay - 1);
    expect(FakeSocket.all).toHaveLength(count);
    vi.advanceTimersByTime(1);
    expect(FakeSocket.all).toHaveLength(count + 1);
    getSocket().drop(RESTART);
  }
  game.reconnect();
  getSocket().accept();
  expect(getSocket().sent[0]).toContain('"language":"en"');
  expect(game.getState().link).toBe('lost');
  getSocket().bring({...HEADER, type: 'view', view: createView(60)});
  expect(game.getState().link).toBe('open');
});

test('another tab takes the place, and this one does not fight', async () => {
  const game = await play();
  getSocket().drop(ELSEWHERE);
  expect(game.getState().link).toBe('elsewhere');
  vi.advanceTimersByTime(60_000);
  expect(FakeSocket.all).toHaveLength(1);
  game.reconnect();
  expect(FakeSocket.all).toHaveLength(2);
});

test('without a seat the player goes back to the start', async () => {
  const game = await play();
  getSocket().drop(NO_SEAT);
  const {lobby, match, problem, link} = game.getState();
  expect([lobby, match, link]).toEqual([null, null, 'open']);
  expect(problem?.code).toBe('no_session');
});

test('leaving closes the connection and frees the seat', async () => {
  const game = await play();
  game.leave();
  await wait();
  expect(getSocket().isClosed).toBe(true);
  expect(requests.at(-1)?.path).toBe('DELETE rooms/current/seat');
  expect(game.getState().match).toBeNull();
  vi.advanceTimersByTime(60_000);
  expect(FakeSocket.all).toHaveLength(1);
});

test('a page that loads again comes back to its room', async () => {
  answers['GET rooms/current'] = [200, LOBBY];
  const game = new OnlineGame(STATION);
  expect(await game.resume()).toBe(true);
  expect(game.getState().lobby?.code).toBe(LOBBY.code);
  expect(FakeSocket.all).toHaveLength(1);
});

test('a page that loads again comes back to its match', async () => {
  answers['GET rooms/current'] = [409, {code: 'match_started', quota: null}];
  const game = new OnlineGame(STATION);
  expect(await game.resume()).toBe(true);
  expect(game.getState().link).toBe('lost');
  getSocket().accept();
  getSocket().bring({...HEADER, type: 'view', view: createView(75)});
  expect(game.getState().link).toBe('open');
  expect(game.getState().match?.view.round).toBe(2);
});

test('a server that does not answer does not take the seat away', async () => {
  answers['GET rooms/current'] = [502, {}];
  const game = new OnlineGame(STATION);
  await expect(game.resume()).rejects.toThrow();
});

test('a new browser starts without any notice', async () => {
  const game = new OnlineGame(STATION);
  expect(await game.resume()).toBe(false);
  expect(game.getState().problem).toBeNull();
});

test('a room that closed does not complain about a code', async () => {
  answers['GET rooms/current'] = [404, {code: 'room_not_found', quota: null}];
  const game = new OnlineGame(STATION);
  expect(await game.resume()).toBe(false);
  expect(game.getState().problem).toBeNull();
});

test('a rematch goes back to the waiting room', async () => {
  const game = await play();
  getSocket().bring({
    ...HEADER,
    type: 'ended',
    crew_has_won: true,
    enemies: [],
    topics: [],
  });
  game.closeMatch();
  await wait();
  expect(requests.at(-1)?.path).toBe('POST rooms/current/rematch');
  expect(game.getState().match).not.toBeNull();
  const lobby = {...LOBBY, code: 'NEWC'};
  getSocket().bring({...HEADER, type: 'lobby', lobby});
  expect(game.getState().match).toBeNull();
  expect(game.getState().lobby?.code).toBe('NEWC');
});

test('a new action forgets the rejection of the last one', async () => {
  const game = await play();
  getSocket().bring({
    ...HEADER,
    type: 'rejected',
    action: '1',
    code: 'too_fast',
  });
  expect(game.getState().match?.rejection?.code).toBe('too_fast');
  game.act({type: 'repair'});
  expect(game.getState().match?.rejection).toBeNull();
});

test('a quiet room warns, and the notice goes away', async () => {
  const game = await openRoom();
  getSocket().bring({...HEADER, type: 'closing', left_ms: 120_000});
  expect(game.getState().closesAtMs).toBe(Date.now() + 120_000);
  game.act({type: 'stay'});
  expect(getSocket().sent.at(-1)).toContain('"type":"stay"');
  getSocket().bring({...HEADER, type: 'closing', left_ms: null});
  expect(game.getState().closesAtMs).toBeNull();
  // Wait for the server to say it again after coming back.
  getSocket().bring({...HEADER, type: 'closing', left_ms: 60_000});
  getSocket().drop(RESTART);
  expect(game.getState().closesAtMs).toBeNull();
});

test('a room that closed alone says why and stays closed', async () => {
  const game = await play();
  getSocket().bring({...HEADER, type: 'closing', left_ms: 1000});
  getSocket().drop(QUIET);
  vi.advanceTimersByTime(10_000);
  expect(FakeSocket.all).toHaveLength(1);
  expect(game.getState()).toMatchObject({
    lobby: null,
    match: null,
    problem: null,
    closesAtMs: null,
    wasClosed: true,
  });
  game.dismissProblem();
  expect(game.getState().wasClosed).toBe(false);
});
