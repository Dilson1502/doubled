/**
 * @file Explain that the AI cannot play now, and offer to go on without it.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {COUNTDOWN_MS, useNow} from '../components/use_now.ts';
import {useLanguage} from '../i18n/index.ts';
import type {QuotaProblem} from '../protocol.ts';
import {formatTime} from '../services/match.ts';

interface Props {
  readonly quota: QuotaProblem;
  readonly onPlayWithoutAi: () => void;
  readonly onWait: () => void;
}

/**
 * Draw the limit of the day or the one of the minute.
 * @return The screen.
 */
export function Quota({quota, onPlayWithoutAi, onWait}: Props): ReactElement {
  const {language, texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  const isDay = quota.reason === 'day';
  const left = quota.retry_at_ms - now;
  let until = texts.quotaPaceOver;
  if (isDay) {
    const time = new Date(quota.retry_at_ms).toLocaleTimeString(
      language === 'es' ? 'es-CO' : 'en-US',
      {hour: 'numeric', minute: '2-digit'},
    );
    until = texts.quotaDayUntil(time);
  } else if (left > 0) {
    until = texts.quotaPaceUntil(formatTime(left));
  }
  return (
    <Screen>
      <div className="centered stack-24">
        <div className="faded-30">
          <Character color="ai" size={120} face="ai" />
        </div>
        <h1 className="title title-20 is-ai">
          {isDay ? texts.quotaDayTitle : texts.quotaPaceTitle}
        </h1>
        <p className="big">{isDay ? texts.quotaDay : texts.quotaPace}</p>
        <p className="big is-main">{until}</p>
        <p className="soft">{texts.nothingLost}</p>
      </div>
      <div className="stack-18">
        <Button onPress={onPlayWithoutAi}>{texts.playWithoutAi}</Button>
        <Button tone="second" onPress={onWait}>
          {texts.waitInRoom}
        </Button>
      </div>
    </Screen>
  );
}
