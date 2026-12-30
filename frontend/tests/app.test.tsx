/**
 * @file Test the first screen.
 */

import {cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {App} from '../src/app.tsx';
import {setLanguage} from '../src/i18n/index.ts';

beforeEach(() => setLanguage('es'));
afterEach(cleanup);

test('the language changes without losing what was on screen', async () => {
  vi.stubGlobal('fetch', async () => Response.json({}));
  render(<App />);
  await screen.findByText('La estación está lista.');
  fireEvent.click(screen.getByRole('button', {name: 'English'}));
  screen.getByText('The station is ready.');
  expect(document.documentElement.lang).toBe('en');
  expect(localStorage.getItem('language')).toBe('en');
});

test('the page says when the server does not answer', async () => {
  vi.stubGlobal('fetch', async () => new Response('', {status: 503}));
  render(<App />);
  await screen.findByText(/no responde/);
});
