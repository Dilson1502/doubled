/**
 * @file Keep the language of this player, who can change it at any moment of a
 * match. The other players are not affected, and the server sends data instead
 * of sentences.
 */

import {useSyncExternalStore} from 'react';

import type {Language} from '../protocol.ts';
import {EN} from './en.ts';
import {ES} from './es.ts';
import {TOPICS} from './topics.ts';

const STORAGE_KEY = 'language';
const TEXTS = {es: ES, en: EN};

/** Name each language in itself, so that anybody finds their own. */
export const LANGUAGES = [
  {id: 'es', name: 'Español'},
  {id: 'en', name: 'English'},
] as const;

/** Hold every text of the page in one language. */
export type Texts = typeof ES;

const listeners = new Set<() => void>();
let current = readPreference();

/**
 * Read the language chosen before or, the first time, the one of the browser.
 * Use English when the browser has another language.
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
  return navigator.language.startsWith('es') ? 'es' : 'en';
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
 * Get the texts of a language that may not be the one of this player.
 * @param language The language.
 * @return Its texts.
 */
export function getTexts(language: Language): Texts {
  return TEXTS[language];
}

/**
 * Write the topic of a round.
 * @param id Its identifier.
 * @param language The language of this player.
 * @return The question, or an empty text for one that this page does not have.
 */
export function getTopic(id: string, language: Language): string {
  return TOPICS[id]?.[language] ?? '';
}

/**
 * Use the language of this player in a component.
 * @return The language and its texts.
 */
export function useLanguage(): {language: Language; texts: Texts} {
  const language = useSyncExternalStore(subscribe, () => current);
  return {language, texts: TEXTS[language]};
}
