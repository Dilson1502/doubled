/**
 * @file Keep the place of a video that plays, stops and jumps.
 */

import {useEffect, useState} from 'react';

/** Draw the videos again this often, in milliseconds. */
const TICK_MS = 50;
// Keep the place after the browser sleeps, instead of jumping ahead.
const MAX_TICK_MS = 250;

/** Hold the state of a video and what can be done with it. */
export interface Playback {
  /** Say how much has been played, in milliseconds. */
  readonly position: number;
  readonly isPlaying: boolean;
  /** Count the jumps, because one may go back to the same scene. */
  readonly jumps: number;
  /** Say whether nobody has played from here yet. */
  readonly isWaiting: boolean;
  readonly toggle: () => void;
  readonly moveTo: (position: number) => void;
}

/**
 * Use a video, which never starts on its own.
 * @param length How long it is, in milliseconds.
 * @return Its state.
 */
export function usePlayback(length: number): Playback {
  const [position, setPosition] = useState(0);
  const [wantsToPlay, setWantsToPlay] = useState(false);
  const [isWaiting, setWaiting] = useState(true);
  const [jumps, setJumps] = useState(0);
  const isOver = position >= length;
  const isPlaying = wantsToPlay && !isOver;

  useEffect(() => {
    if (!isPlaying) return undefined;
    let last = performance.now();
    const timer = setInterval(() => {
      const now = performance.now();
      const passed = Math.min(now - last, MAX_TICK_MS);
      last = now;
      setPosition((before) => Math.min(before + passed, length));
    }, TICK_MS);
    return () => clearInterval(timer);
  }, [isPlaying, length]);

  const toggle = () => {
    if (isOver) setPosition(0);
    setWantsToPlay(!isPlaying);
    setWaiting(false);
  };
  const moveTo = (to: number) => {
    setPosition(to);
    setJumps(jumps + 1);
    setWantsToPlay(isPlaying);
    setWaiting(!isPlaying);
  };
  return {position, isPlaying, jumps, isWaiting, toggle, moveTo};
}
