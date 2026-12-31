/**
 * @file Keep how this player wants to hear the game: one choice for the whole
 * page, which it remembers.
 */

import {useSyncExternalStore} from 'react';

/** Hold what the player chose. */
export interface SoundSettings {
  readonly isOn: boolean;
  /** Go from 0 to 1. */
  readonly volume: number;
  /** Say whether only this player hears it, so that private sounds may play. */
  readonly hasHeadphones: boolean;
}

const KEYS = {isOn: 'sound', volume: 'volume', hasHeadphones: 'headphones'};
const ON = 'on';
const OFF = 'off';
const DEFAULT_VOLUME = 0.8;

const listeners = new Set<() => void>();
let current = readSettings();

/**
 * Read one value that the browser remembers.
 * @param key Name of the value.
 * @return The value, or null when there is none.
 */
function readValue(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    // Ignore it: the browser may block the storage.
    return null;
  }
}

/**
 * Read what the player chose before. There is sound until they turn it off.
 * @return The settings.
 */
function readSettings(): SoundSettings {
  const saved = readValue(KEYS.volume);
  const volume = Number(saved);
  const isValid = saved !== null && volume >= 0 && volume <= 1;
  return {
    isOn: readValue(KEYS.isOn) !== OFF,
    volume: isValid ? volume : DEFAULT_VOLUME,
    hasHeadphones: readValue(KEYS.hasHeadphones) === ON,
  };
}

/**
 * Get the settings outside of a component.
 * @return The settings.
 */
export function getSound(): SoundSettings {
  return current;
}

/**
 * Change the settings, remember them and tell everything that depends on them.
 * @param change What is different.
 */
export function changeSound(change: Partial<SoundSettings>): void {
  current = {...current, ...change};
  try {
    localStorage.setItem(KEYS.isOn, current.isOn ? ON : OFF);
    localStorage.setItem(KEYS.volume, String(current.volume));
    localStorage.setItem(KEYS.hasHeadphones, current.hasHeadphones ? ON : OFF);
  } catch {
    // Keep it only for this visit when the browser blocks the storage.
  }
  for (const listener of listeners) listener();
}

/**
 * Run something after each change of the settings.
 * @param listener What to run.
 * @return Function that stops it.
 */
export function subscribeToSound(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/**
 * Use the settings in a component.
 * @return The settings.
 */
export function useSound(): SoundSettings {
  return useSyncExternalStore(subscribeToSound, getSound);
}
