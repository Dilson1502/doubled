/**
 * @file Test the manual and the videos.
 */

import {act, cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {App} from '../src/app.tsx';
import {EN} from '../src/i18n/en.ts';
import {ES} from '../src/i18n/es.ts';
import {setLanguage} from '../src/i18n/index.ts';
import {TOPICS} from '../src/i18n/topics.ts';
import {Manual, Videos} from '../src/manual/index.tsx';
import {
  SCENE_MS,
  countLetters,
  getNumber,
  getStep,
  isChanged,
  measureLift,
} from '../src/manual/timeline.ts';
import {VIDEOS} from '../src/manual/videos.ts';
import {REPAIR_ALONE_MS, REPAIR_MS} from '../src/services/match.ts';
import {SimulatedGame} from '../src/simulation/game.ts';
import {PROVIDER, STATION} from './station.ts';

beforeEach(() => {
  setLanguage('es');
  vi.useFakeTimers();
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
 * Let the time pass.
 * @param ms Milliseconds.
 */
function wait(ms: number): void {
  act(() => {
    vi.advanceTimersByTime(ms);
  });
}

/**
 * Read the caption that is said aloud.
 * @return The caption.
 */
function readCaption(): string | null {
  return screen.getByRole('status').textContent;
}

test('a number moves between its keys and stays at both ends', () => {
  const track = [
    {at: 100, value: 0},
    {at: 200, value: 10},
  ];
  expect([0, 100, 150, 200, 900].map((time) => getNumber(track, time))).toEqual(
    [0, 0, 5, 10, 10],
  );
  expect(getNumber(7, 150)).toBe(7);
});

test('a step jumps at its key', () => {
  const keys = [
    {at: 0, value: 'a'},
    {at: 100, value: 'b'},
  ];
  expect(getStep(keys, 99, '')).toBe('a');
  expect(getStep(keys, 100, '')).toBe('b');
  expect(getStep([], 100, 'none')).toBe('none');
});

test('a flicker starts late and ends changed', () => {
  expect(isChanged(undefined, 1000)).toBe(false);
  expect(isChanged(1000, 999)).toBe(false);
  expect(isChanged(1000, 1300)).toBe(false);
  expect(isChanged(1000, 1800)).toBe(true);
});

test('a hop ends on the floor', () => {
  expect(measureLift(0, 1000, 1250)).toBe(26);
  expect(measureLift(0, 1000, 1500)).toBe(0);
});

test('letters appear one by one', () => {
  expect(countLetters(1000, 900)).toBe(0);
  expect(countLetters(1000, 1100, 50)).toBe(2);
});

test('the manual goes through every page and back to its contents', () => {
  render(<Manual onClose={vi.fn()} />);
  const pages = Object.values(ES.manualPages);
  fireEvent.click(screen.getByText(ES.manualPages.goal.title));
  for (const {title, points} of pages) {
    // Search by text, which is much faster than by role.
    screen.getByText(title);
    for (const point of points) screen.getByText(point);
    const isLast = title === pages.at(-1)?.title;
    fireEvent.click(screen.getByText(isLast ? ES.done : ES.next));
  }
  screen.getByText(ES.manualTitle);
}, 20_000);

test('the language changes without leaving the page of the manual', () => {
  render(<Manual onClose={vi.fn()} />);
  press(ES.manualPages.map.title);
  press('English');
  screen.getByRole('heading', {name: EN.manualPages.map.title});
  press(EN.previous);
  screen.getByRole('heading', {name: EN.manualPages.topic.title});
});

test('the manual opens the video that was chosen', () => {
  render(<Manual onClose={vi.fn()} />);
  press(ES.videoTitles.host);
  expect(readCaption()).toBe(ES.videoCaptions.chooseAi);
  press(ES.contents);
  screen.getByRole('heading', {name: ES.manualTitle});
});

test('a video waits, plays, stops and plays again', () => {
  render(<Videos onClose={vi.fn()} />);
  wait(2 * SCENE_MS);
  expect(readCaption()).toBe(ES.videoCaptions.friends);
  press(ES.play);
  wait(SCENE_MS + 100);
  expect(readCaption()).toBe(ES.videoCaptions.impostor);
  press(ES.pause);
  wait(2 * SCENE_MS);
  expect(readCaption()).toBe(ES.videoCaptions.impostor);
  press(ES.play);
  wait(10 * SCENE_MS);
  expect(readCaption()).toBe(ES.videoCaptions.motto);
  press(ES.play);
  expect(readCaption()).toBe(ES.videoCaptions.friends);
});

test('the language changes in the middle of a video', () => {
  render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  wait(4 * SCENE_MS + 1500);
  expect(readCaption()).toBe(ES.videoCaptions.talk);
  press('English');
  expect(readCaption()).toBe(EN.videoCaptions.talk);
  screen.getByRole('button', {name: EN.pause});
  wait(SCENE_MS);
  expect(readCaption()).toBe(EN.videoCaptions.motto);
});

test('a mark jumps to its scene, and keeps playing or waiting', () => {
  render(<Videos onClose={vi.fn()} />);
  press(ES.sceneOf(3, 6));
  expect(readCaption()).toBe(ES.videoCaptions.alone);
  screen.getByRole('button', {name: ES.play});
  press(ES.play);
  press(ES.sceneOf(5, 6));
  expect(readCaption()).toBe(ES.videoCaptions.talk);
  screen.getByRole('button', {name: ES.pause});
});

test('another video starts from its first scene without playing', () => {
  render(<Videos onClose={vi.fn()} />);
  press(ES.play);
  wait(SCENE_MS + 100);
  press(ES.videoTitles.votes);
  expect(readCaption()).toBe(ES.videoCaptions.twoVotes);
  wait(2 * SCENE_MS);
  expect(readCaption()).toBe(ES.videoCaptions.twoVotes);
});

test('with less movement the scenes change but nobody moves', () => {
  vi.stubGlobal('matchMedia', () => ({matches: true}));
  const {container} = render(<Videos onClose={vi.fn()} />);
  const read = () => container.querySelector('.scene')?.innerHTML;
  press(ES.play);
  const before = read();
  wait(1000);
  expect(read()).toBe(before);
  wait(SCENE_MS);
  expect(readCaption()).toBe(ES.videoCaptions.impostor);
});

test('every scene can be drawn from its start to its end', () => {
  render(<Videos onClose={vi.fn()} />);
  for (const {id, scenes} of VIDEOS) {
    press(ES.videoTitles[id]);
    press(ES.play);
    for (const {caption} of scenes) {
      wait(100);
      expect(readCaption()).toBe(ES.videoCaptions[caption]);
      wait(SCENE_MS - 100);
    }
    screen.getByRole('button', {name: ES.play});
  }
});

test('the videos show the times of a repair', () => {
  const scenes = VIDEOS.flatMap((video) => video.scenes);
  const countSteps = (caption: string) =>
    scenes.find((scene) => scene.caption === caption)?.steps?.total;
  expect(countSteps('stayStill')).toBe(REPAIR_MS / 1000);
  expect(countSteps('repairAlone')).toBe(REPAIR_ALONE_MS / 1000);
});

test('the videos do not reveal which real topics are similar', () => {
  const real = Object.values(TOPICS).flatMap(({es, en}) => [es, en]);
  for (const {videoLines} of [ES, EN]) {
    expect(real).not.toContain(videoLines.topic);
    expect(real).not.toContain(videoLines.similarTopic);
  }
});

test('the help of a match opens the videos and comes back', () => {
  render(
    <App provider={PROVIDER} game={new SimulatedGame(STATION, 'meeting')} />,
  );
  press(ES.openHelp);
  press(ES.videos);
  press(ES.goBack);
  screen.getByText(ES.helpTitle);
});
