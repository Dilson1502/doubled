/**
 * @file Show the first screen, and whether the server answers.
 */

import {useEffect, useState} from 'react';
import type {ReactElement} from 'react';

import {fetchStation} from './clients/backend.ts';
import {LanguagePicker} from './components/language_picker.tsx';
import {useLanguage} from './i18n/index.ts';

type Status = 'connecting' | 'ready' | 'unavailable';

/**
 * Draw the whole page.
 * @return The page.
 */
export function App(): ReactElement {
  const {language, texts} = useLanguage();
  const [status, setStatus] = useState<Status>('connecting');

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  useEffect(() => {
    const controller = new AbortController();
    fetchStation(controller.signal).then(
      () => setStatus('ready'),
      () => {
        if (!controller.signal.aborted) setStatus('unavailable');
      },
    );
    return () => controller.abort();
  }, []);

  return (
    <main>
      <LanguagePicker />
      <h1>Doubled</h1>
      <p>{texts.motto}</p>
      <p role="status">{texts[status]}</p>
    </main>
  );
}
