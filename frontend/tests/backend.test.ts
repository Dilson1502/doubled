/**
 * @file Test the requests to the backend.
 */

import {expect, test, vi} from 'vitest';

import {fetchStation} from '../src/clients/backend.ts';

const {signal} = new AbortController();

test('the station comes from the API', async () => {
  const fake = vi.fn(async () => Response.json({width: 17}));
  vi.stubGlobal('fetch', fake);
  expect((await fetchStation(signal)).width).toBe(17);
  expect(fake).toHaveBeenCalledWith('/api/v1/station', {signal});
});

test('a rejected request keeps the explanation of the server', async () => {
  const body = {code: 'room_full', quota: null};
  vi.stubGlobal('fetch', async () => Response.json(body, {status: 409}));
  await expect(fetchStation(signal)).rejects.toMatchObject({problem: body});
});

test('without an explanation, the server is not available', async () => {
  const problem = {code: 'unavailable', quota: null};
  vi.stubGlobal('fetch', async () => new Response('<html>', {status: 502}));
  await expect(fetchStation(signal)).rejects.toMatchObject({problem});
  vi.stubGlobal('fetch', async () => {
    throw new TypeError('network');
  });
  await expect(fetchStation(signal)).rejects.toMatchObject({problem});
});
