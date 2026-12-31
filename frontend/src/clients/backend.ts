/**
 * @file Request the data of the backend over HTTP.
 */

import type {
  CreateRoomRequest,
  InterviewRequest,
  JoinRoomRequest,
  LobbyView,
  ModelProvider,
  Problem,
  RoomOptions,
  RoomResponse,
  Station,
} from '../protocol.ts';

const BASE = '/api/v1';
const NO_CONTENT = 204;

/** Say what to show when the server does not explain an error. */
const UNKNOWN_PROBLEM: Problem = {code: 'unavailable', quota: null};

/** Report that the API rejected a request or did not answer. */
export class ApiError extends Error {
  readonly problem: Problem;

  /**
   * Create the error.
   * @param problem Explanation of the server.
   */
  constructor(problem: Problem) {
    super(problem.code);
    this.problem = problem;
  }
}

/**
 * Read the explanation of an error.
 * @param response Response of the server, or of a proxy that has no answer.
 * @return The problem.
 */
async function readProblem(response: Response): Promise<Problem> {
  try {
    const body = (await response.json()) as Partial<Problem>;
    if (!body.code) return UNKNOWN_PROBLEM;
    return {code: body.code, quota: body.quota ?? null};
  } catch {
    return UNKNOWN_PROBLEM;
  }
}

/**
 * Request a resource and turn failures into `ApiError`.
 * @param path Path of the resource.
 * @param options Options of `fetch`.
 * @return Body of the response.
 */
async function request<T>(path: string, options: RequestInit): Promise<T> {
  let response;
  try {
    response = await fetch(`${BASE}/${path}`, options);
  } catch {
    throw new ApiError(UNKNOWN_PROBLEM);
  }
  if (!response.ok) throw new ApiError(await readProblem(response));
  if (response.status === NO_CONTENT) return undefined as T;
  return (await response.json()) as T;
}

/**
 * Send a body to the server.
 * @param method Method of the request.
 * @param path Path of the resource.
 * @param body What to send.
 * @return Body of the response.
 */
function send<T>(method: string, path: string, body: unknown): Promise<T> {
  return request(path, {
    method,
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body),
  });
}

/**
 * Request the map.
 * @param signal Signal that cancels the request.
 * @return The station.
 */
export function fetchStation(signal: AbortSignal): Promise<Station> {
  return request('station', {signal});
}

/**
 * Request who receives the texts of the players.
 * @param signal Signal that cancels the request.
 * @return The provider of the model.
 */
export function fetchModelProvider(
  signal: AbortSignal,
): Promise<ModelProvider> {
  return request('model-provider', {signal});
}

/**
 * Create a room, and receive the cookie of the seat.
 * @param body Name, language, mode and options.
 * @return The link and the waiting room.
 */
export function createRoom(body: CreateRoomRequest): Promise<RoomResponse> {
  return send('POST', 'rooms', body);
}

/**
 * Join a room, and receive the cookie of the seat.
 * @param body Name, language and key.
 * @return The link and the waiting room.
 */
export function joinRoom(body: JoinRoomRequest): Promise<RoomResponse> {
  return send('POST', 'rooms/join', body);
}

/**
 * Request the waiting room of this player.
 * @return The waiting room.
 */
export function fetchLobby(): Promise<LobbyView> {
  return request('rooms/current', {});
}

/**
 * Change the options of the room, as the host.
 * @param options The new ones.
 * @return The waiting room.
 */
export function changeOptions(options: RoomOptions): Promise<LobbyView> {
  return send('PUT', 'rooms/current/options', options);
}

/**
 * Send the interview of this player.
 * @param body The answers.
 * @return The waiting room.
 */
export function sendInterview(body: InterviewRequest): Promise<LobbyView> {
  return send('PUT', 'rooms/current/interview', body);
}

/**
 * Start the match, as the host.
 * @return Nothing: the view arrives over the WebSocket.
 */
export function startMatch(): Promise<void> {
  return request('rooms/current/start', {method: 'POST'});
}

/**
 * Take everybody back to the waiting room after a match.
 * @return Nothing: the waiting room arrives over the WebSocket.
 */
export function requestRematch(): Promise<void> {
  return request('rooms/current/rematch', {method: 'POST'});
}

/**
 * Leave the seat.
 * @return Nothing.
 */
export function leaveRoom(): Promise<void> {
  return request('rooms/current/seat', {method: 'DELETE'});
}
