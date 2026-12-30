/**
 * @file Test the requests to the backend.
 */

import {expect, test, vi} from 'vitest';

import {ApiError, fetchStation} from '../src/clients/backend.ts';

const {signal} = new AbortController();

test('the station comes from the API', async () => {
  const fake = vi.fn(async () => Response.json({width: 17}));
  vi.stubGlobal('fetch', fake);
  expect((await fetchStation(signal)).width).toBe(17);
  expect(fake).toHaveBeenCalledWith('/api/v1/station', {signal});
});

test('a rejected request says its status', async () => {
  vi.stubGlobal('fetch', async () => new Response('', {status: 503}));
  await expect(fetchStation(signal)).rejects.toEqual(new ApiError(503));
});

test('a request without an answer has no status', async () => {
  vi.stubGlobal('fetch', async () => {
    throw new TypeError('network');
  });
  await expect(fetchStation(signal)).rejects.toMatchObject({status: null});
});
