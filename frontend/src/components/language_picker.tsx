/**
 * @file Draw the control that changes the language at any moment.
 */

import type {ReactElement} from 'react';

import {LANGUAGES, setLanguage, useLanguage} from '../i18n/index.ts';

/**
 * Draw one button per language.
 * @return The control.
 */
export function LanguagePicker(): ReactElement {
  const {language, texts} = useLanguage();
  return (
    <div className="languages" role="group" aria-label={texts.language}>
      {LANGUAGES.map(({id, name}) => (
        <button
          key={id}
          type="button"
          lang={id}
          aria-pressed={id === language}
          onClick={() => setLanguage(id)}
        >
          {name}
        </button>
      ))}
    </div>
  );
}
