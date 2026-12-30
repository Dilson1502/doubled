/**
 * @file Keep the language of this player, who can change it at any moment of a
 * match. The other players are not affected, and the server sends data instead
 * of sentences.
 */

import {useSyncExternalStore} from 'react';

import type {Language} from '../protocol.ts';
import {EN} from './en.ts';
import {ES} from './es.ts';

const STORAGE_KEY = 'language';
const TEXTS = {es: ES, en: EN};

/** Name each language in itself, so that anybody finds their own. */
export const LANGUAGES = [
  {id: 'es', name: 'Español'},
  {id: 'en', name: 'English'},
] as const;

const listeners = new Set<() => void>();
let current = readPreference();

/**
 * Read the language chosen before or, the first time, the one of the browser.
 * @return The language.
 */
function readPreference(): Language {
  let saved = null;
  try {
    saved = localStorage.getItem(STORAGE_KEY);
  } catch {
    // Ignore it: the browser may block the storage.
  }
  if (saved === 'es' || saved === 'en') return saved;
  return navigator.language.startsWith('en') ? 'en' : 'es';
}

/**
 * Change the language and draw again everything that shows a text.
 * @param language The new one.
 */
export function setLanguage(language: Language): void {
  current = language;
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Keep it only for this visit when the browser blocks the storage.
  }
  for (const listener of listeners) listener();
}

/**
 * Run something after each change of language.
 * @param listener What to run.
 * @return Function that stops it.
 */
function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/**
 * Use the language of this player in a component.
 * @return The language and its texts.
 */
export function useLanguage(): {language: Language; texts: typeof ES} {
  const language = useSyncExternalStore(subscribe, () => current);
  return {language, texts: TEXTS[language]};
}
