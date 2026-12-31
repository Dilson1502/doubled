/**
 * @file Test the voice of the videos and its recordings.
 */

import {createHash} from 'node:crypto';
import {existsSync, readFileSync} from 'node:fs';

import {act, cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {EN} from '../src/i18n/en.ts';
import {ES} from '../src/i18n/es.ts';
import {setLanguage} from '../src/i18n/index.ts';
import {Videos} from '../src/manual/index.tsx';
import {SCENE_MS} from '../src/manual/timeline.ts';

interface Recording {
  readonly seconds: number;
  readonly text: string;
}

const FOLDER = 'public/voice';
const SECONDS = 4;
const played: {url: string; from: number; isOver: boolean}[] = [];

/** Imitate the sound of the browser, and write down what it plays. */
class FakeAudioContext {
  readonly state = 'running';
  readonly destination = {};

  /**
   * Prepare a recording, which here is its address.
   * @param data The address, as bytes.
   * @return The recording.
   */
  async decodeAudioData(data: ArrayBuffer): Promise<object> {
    return {url: new TextDecoder().decode(data), duration: SECONDS};
  }

  /**
   * Create something that plays a recording.
   * @return It.
   */
  createBufferSource(): object {
    const entry = {url: '', from: 0, isOver: false};
    return {
      set buffer(clip: {url: string}) {
        entry.url = clip.url;
      },
      connect: vi.fn(),
      start: (_when: number, from: number) => {
        entry.from = from;
        played.push(entry);
      },
      stop: () => {
        entry.isOver = true;
      },
    };
  }
}

beforeEach(() => {
  localStorage.clear();
  setLanguage('es');
  played.length = 0;
  vi.useFakeTimers();
  vi.stubGlobal('AudioContext', FakeAudioContext);
  vi.stubGlobal('fetch', async (url: string) => new Response(url));
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

/**
 * Press the button with a name.
 * @param name Its text.
 */
function press(name: string): void {
  fireEvent.click(screen.getByRole('button', {name}));
}

/**
 * Let the time pass, and the recordings arrive.
 * @param ms Milliseconds.
 */
async function wait(ms: number): Promise<void> {
  await act(() => vi.advanceTimersByTimeAsync(ms));
}

/**
 * List what sounds at this moment.
 * @return The addresses.
 */
function listSounding(): string[] {
  return played.filter(({isOver}) => !isOver).map(({url}) => url);
}

test('the voice waits for the person and follows the scenes', async () => {
  render(<Videos onClose={vi.fn()} />);
  await wait(SCENE_MS);
  expect(played).toEqual([]);
  press(ES.play);
  await wait(200);
  expect(listSounding()).toEqual(['/voice/es/friends.mp3']);
  await wait(SCENE_MS);
  expect(listSounding()).toEqual(['/voice/es/impostor.mp3']);
  press(ES.pause);
  expect(listSounding()).toEqual([]);
});

test('the voice changes its language at the same moment', async () => {
  render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  await wait(2000);
  press('English');
  await wait(100);
  expect(listSounding()).toEqual(['/voice/en/friends.mp3']);
  expect(played.at(-1)?.from).toBeCloseTo(2, 0);
});

test('the voice can be turned off, and stays so', async () => {
  const {unmount} = render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  await wait(200);
  press(ES.voice);
  expect(listSounding()).toEqual([]);
  screen.getByRole('button', {name: ES.pause});
  unmount();
  render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  await wait(200);
  expect(listSounding()).toEqual([]);
  press(ES.voice);
  await wait(100);
  expect(listSounding()).toEqual(['/voice/es/friends.mp3']);
});

test('a jump to the same scene says it again', async () => {
  render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  await wait(2000);
  press(ES.sceneOf(1, 6));
  await wait(100);
  expect(played.length).toBe(2);
  expect(played.at(-1)?.from).toBeLessThan(0.2);
  expect(listSounding().length).toBe(1);
});

test('closing the videos stops the voice', async () => {
  const {unmount} = render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  await wait(200);
  unmount();
  expect(listSounding()).toEqual([]);
});

test('the video goes on when a recording does not arrive', async () => {
  vi.stubGlobal('fetch', async () => new Response('', {status: 404}));
  render(<Videos onClose={vi.fn()} />);
  press(ES.videoTitles.host);
  press(ES.play);
  await wait(SCENE_MS + 100);
  expect(played).toEqual([]);
  expect(screen.getByRole('status').textContent).toBe(
    ES.videoCaptions.chooseLives,
  );
});

test('every caption is recorded as it is written', () => {
  const list = JSON.parse(readFileSync(`${FOLDER}/list.json`, 'utf8')) as {
    [language: string]: {[caption: string]: Recording};
  };
  for (const [language, {videoCaptions}] of Object.entries({es: ES, en: EN})) {
    const recordings = list[language] ?? {};
    expect(Object.keys(recordings)).toEqual(Object.keys(videoCaptions));
    for (const [name, text] of Object.entries(videoCaptions)) {
      // Run `docker compose run --rm --build narration` if this fails.
      const mark = createHash('sha256').update(text).digest('hex');
      expect(recordings[name]?.text, `${language}/${name}`).toBe(mark);
      expect(recordings[name]?.seconds).toBeLessThan(SCENE_MS / 1000);
      expect(existsSync(`${FOLDER}/${language}/${name}.mp3`)).toBe(true);
    }
  }
});
