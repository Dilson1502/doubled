/**
 * @file Share one clock among the components that show time or movement.
 */

import {useCallback, useSyncExternalStore} from 'react';

/** Update the countdowns this often. */
export const COUNTDOWN_MS = 250;
/** Update the characters that walk this often. */
export const WALK_MS = 60;

/**
 * Use the current time, rounded down so that it changes only at each step.
 * @param stepMs Time between changes, in milliseconds.
 * @return Time of the browser, in milliseconds.
 */
export function useNow(stepMs: number): number {
  const subscribe = useCallback(
    (listener: () => void) => {
      const timer = setInterval(listener, stepMs);
      return () => clearInterval(timer);
    },
    [stepMs],
  );
  return useSyncExternalStore(
    subscribe,
    () => Math.floor(Date.now() / stepMs) * stepMs,
  );
}
