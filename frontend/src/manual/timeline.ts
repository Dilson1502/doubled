/**
 * @file Compute how something looks at each moment of a scene. Everything
 * depends only on the time, so a scene can stop, jump or change its language
 * without losing its place.
 */

/** Give every scene this length, in milliseconds. */
export const SCENE_MS = 5000;
/** Look finished at this moment, for whoever does not see it move. */
export const SETTLED_MS = 4000;

const HOP_MS = 500;
const HOP_HEIGHT = 26;
const STEP_MS = 150;
const STEP_HEIGHT = 3;
const FLICKER_MS = 800;
// Keep under three flashes per second, which are safe for everybody.
const FLASH_MS = 200;
const LETTER_MS = 45;

/** Say what a value is from a moment on. */
export interface Key<T> {
  readonly at: number;
  readonly value: T;
}

/** Hold a number that never changes, or the moments between which it moves. */
export type Track = number | ReadonlyArray<Key<number>>;

/**
 * Find the last key that has already happened.
 * @param keys The keys, in order. The first one counts from the start.
 * @param time Time since the scene started, in milliseconds.
 * @return The key and the one after it, if they exist.
 */
function findKeys<T>(
  keys: ReadonlyArray<Key<T>>,
  time: number,
): [Key<T> | undefined, Key<T> | undefined] {
  const next = keys.findIndex(({at}) => at > time);
  if (next === -1) return [keys.at(-1), undefined];
  return [keys[Math.max(0, next - 1)], keys[next]];
}

/**
 * Get a value that jumps from one key to the next.
 * @param keys The keys, in order.
 * @param time Time since the scene started, in milliseconds.
 * @param otherwise What to return when there are no keys.
 * @return The value.
 */
export function getStep<T>(
  keys: ReadonlyArray<Key<T>>,
  time: number,
  otherwise: T,
): T {
  return findKeys(keys, time)[0]?.value ?? otherwise;
}

/**
 * Get a number that moves evenly from one key to the next.
 * @param track The number or its keys.
 * @param time Time since the scene started, in milliseconds.
 * @return The number.
 */
export function getNumber(track: Track, time: number): number {
  if (typeof track === 'number') return track;
  const [last, next] = findKeys(track, time);
  if (!last) return 0;
  if (!next || time <= last.at) return last.value;
  const part = (time - last.at) / (next.at - last.at);
  return last.value + (next.value - last.value) * part;
}

/**
 * Tell whether a number is moving.
 * @param track The number or its keys.
 * @param time Time since the scene started, in milliseconds.
 * @return Whether it is.
 */
function isMoving(track: Track, time: number): boolean {
  if (typeof track === 'number') return false;
  const [last, next] = findKeys(track, time);
  if (!last || !next) return false;
  return time >= last.at && last.value !== next.value;
}

/**
 * Measure how far from the floor somebody is, who walks or hops.
 * @param x Where they are, from side to side.
 * @param hopAt When they hop, if they do.
 * @param time Time since the scene started, in milliseconds.
 * @return The distance.
 */
export function measureLift(
  x: Track,
  hopAt: number | undefined,
  time: number,
): number {
  if (hopAt !== undefined && time > hopAt && time < hopAt + HOP_MS) {
    const part = (time - hopAt) / HOP_MS;
    return HOP_HEIGHT * (1 - (2 * part - 1) ** 2);
  }
  const isUp = isMoving(x, time) && Math.floor(time / STEP_MS) % 2 === 0;
  return isUp ? STEP_HEIGHT : 0;
}

/**
 * Tell whether something that flickers has already changed.
 * @param at When it starts to change, if it does.
 * @param time Time since the scene started, in milliseconds.
 * @return Whether it looks changed at this moment.
 */
export function isChanged(at: number | undefined, time: number): boolean {
  if (at === undefined || time < at) return false;
  if (time >= at + FLICKER_MS) return true;
  return Math.floor((time - at) / FLASH_MS) % 2 === 0;
}

/**
 * Count the letters of a text that are already written.
 * @param at When the first one appears.
 * @param time Time since the scene started, in milliseconds.
 * @param letterMs Time that each letter takes.
 * @return The letters. It may be more than the text has.
 */
export function countLetters(
  at: number,
  time: number,
  letterMs: number = LETTER_MS,
): number {
  return Math.max(0, Math.floor((time - at) / letterMs));
}
