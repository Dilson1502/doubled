/**
 * @file Draw the bar of every screen, with the sound, the language and the help.
 */

import {createContext, useContext} from 'react';
import type {ReactElement, ReactNode} from 'react';

import {LANGUAGES, setLanguage, useLanguage} from '../i18n/index.ts';
import {SoundButton} from './sound_button.tsx';

/** Open the help over the current screen, which keeps its state. */
export const HelpContext = createContext<() => void>(() => undefined);

/**
 * Draw the bar.
 * @return The bar. What it receives goes on its left side.
 */
export function Bar({children}: {readonly children?: ReactNode}): ReactElement {
  const {language, texts} = useLanguage();
  const openHelp = useContext(HelpContext);
  return (
    <div className="bar">
      <div className="bar-left">{children}</div>
      <div className="bar-right">
        <SoundButton />
        <div className="languages" role="group" aria-label={texts.language}>
          {LANGUAGES.map(({id, name}) => (
            <button
              key={id}
              type="button"
              lang={id}
              aria-label={name}
              aria-pressed={id === language}
              onClick={() => setLanguage(id)}
            >
              {id.toUpperCase()}
            </button>
          ))}
        </div>
        <button
          type="button"
          className="help"
          aria-label={texts.openHelp}
          onClick={openHelp}
        >
          ?
        </button>
      </div>
    </div>
  );
}
