/**
 * @file Test the controls of the sound, and what a phone plays when it is
 * touched.
 */

import {act, cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {App} from '../src/app.tsx';
import {ES} from '../src/i18n/es.ts';
import {setLanguage} from '../src/i18n/index.ts';
import * as audio from '../src/services/audio.ts';
import * as cues from '../src/services/cues.ts';
import {changeSound, getSound} from '../src/services/sound.ts';
import {SimulatedGame} from '../src/simulation/game.ts';
import type {SceneName} from '../src/simulation/scenes.ts';
import {PROVIDER, STATION} from './station.ts';

beforeEach(() => {
  setLanguage('es');
  changeSound({isOn: true, volume: 0.6, hasHeadphones: false});
  const context = {resume: async () => undefined} as AudioContext;
  const output = {context, output: {} as AudioNode};
  vi.spyOn(audio, 'unlockAudio').mockReturnValue(output);
  vi.spyOn(cues, 'playCue').mockReturnValue();
});
afterEach(cleanup);

/**
 * Open the page.
 * @param scene Screen to show, or null for the first one.
 */
function openPage(scene: SceneName | null = null): void {
  const game = new SimulatedGame(STATION, scene);
  render(<App provider={PROVIDER} game={game} />);
}

/**
 * Find a button without asking for its role, which takes long on the map.
 * @param name Its text or its label.
 * @return The button.
 */
function findButton(name: string): HTMLElement {
  return screen.queryByLabelText(name) ?? screen.getByText(name);
}

/**
 * Press a button and wait for its sound.
 * @param name Text of the button.
 */
async function press(name: string): Promise<void> {
  await act(async () => {
    fireEvent.click(findButton(name));
  });
}

test('one touch silences the page and another one brings it back', async () => {
  openPage();
  await press(ES.mute);
  expect(getSound().isOn).toBe(false);
  expect(localStorage.getItem('sound')).toBe('off');
  await press(ES.unmute);
  expect(getSound().isOn).toBe(true);
});

test('the manual silences the music until it closes', async () => {
  const bringBack = vi.fn();
  const hush = vi.spyOn(audio, 'hushMusic').mockReturnValue(bringBack);
  openPage();
  await press(ES.howToPlay);
  expect(hush).toHaveBeenCalledTimes(1);
  expect(bringBack).not.toHaveBeenCalled();
  await press(ES.back);
  expect(bringBack).toHaveBeenCalledTimes(1);
});

test('the volume is remembered', async () => {
  openPage('map');
  await press(ES.openHelp);
  const slider = screen.getByLabelText(ES.volume);
  fireEvent.change(slider, {target: {value: '25'}});
  expect(getSound().volume).toBe(0.25);
  expect(localStorage.getItem('volume')).toBe('0.25');
});

test('the buttons sound before a match', async () => {
  openPage();
  await press(ES.createRoom);
  expect(cues.playCue).toHaveBeenCalledWith('tap');
});

test.each([
  'map',
  'encounter_impostor',
  'vote',
  'replaced',
] satisfies SceneName[])('a touch is silent in %s', async (scene) => {
  openPage(scene);
  for (const button of document.querySelectorAll('button')) {
    await act(async () => {
      fireEvent.click(button);
    });
  }
  expect(cues.playCue).not.toHaveBeenCalledWith('tap');
});

test('with headphones, a match answers to the touches', async () => {
  changeSound({hasHeadphones: true});
  openPage('map');
  await press(ES.openHelp);
  expect(cues.playCue).toHaveBeenCalledWith('tap');
});
