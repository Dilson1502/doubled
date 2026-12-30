/**
 * @file Request the data of the backend over HTTP.
 */

import type {Station} from '../protocol.ts';

const BASE = '/api/v1';

/** Report that the API rejected a request or did not answer. */
export class ApiError extends Error {
  readonly status: number | null;

  /**
   * Create the error.
   * @param status Status of the response, or null without one.
   */
  constructor(status: number | null) {
    super(`status ${status}`);
    this.status = status;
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
    throw new ApiError(null);
  }
  if (!response.ok) throw new ApiError(response.status);
  return (await response.json()) as T;
}

/**
 * Request the map.
 * @param signal Signal that cancels the request.
 * @return The station.
 */
export function fetchStation(signal: AbortSignal): Promise<Station> {
  return request('station', {signal});
}
