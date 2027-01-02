/**
 * @file Warn that a quiet room is going to close, over any screen.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import {formatTime} from '../services/match.ts';
import {Button} from './button.tsx';
import {COUNTDOWN_MS, useNow} from './use_now.ts';

interface Props {
  /** Hold when it closes, by the clock of the browser, in milliseconds. */
  readonly closesAt: number;
  readonly onStay: () => void;
}

/**
 * Draw the notice, with the button that keeps the room open for everybody.
 * @return The notice.
 */
export function ClosingNotice({closesAt, onStay}: Props): ReactElement {
  const {texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  return (
    <section className="closing" role="alert">
      <h2>
        {texts.roomCloses}{' '}
        <span className="is-main" role="timer">
          {formatTime(closesAt - now)}
        </span>
      </h2>
      <p>{texts.roomIsQuiet}</p>
      <Button isSmall onPress={onStay}>
        {texts.stay}
      </Button>
    </section>
  );
}
