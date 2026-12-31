/**
 * @file Tell the player that the connection was lost.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Clock} from '../components/clock.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {MatchState} from '../services/game.ts';
import {findOwn} from '../services/match.ts';

interface Props {
  readonly match: MatchState | null;
  /** Say that the same player opened the game in another place. */
  readonly isElsewhere: boolean;
  readonly onRetry: () => void;
}

/**
 * Draw the notice, over the screen that the player will find again.
 * @return The screen.
 */
export function Offline({match, isElsewhere, onRetry}: Props): ReactElement {
  const {texts} = useLanguage();
  return (
    <Screen isDeep left={match && <Clock match={match} />}>
      <div className="centered stack-24" role="alert">
        <div className="faded-45">
          <Character
            color={match ? findOwn(match).color : 'yellow'}
            size={144}
          />
        </div>
        <h1 className="title title-20 is-main">
          {isElsewhere ? texts.elsewhereTitle : texts.offlineTitle}
        </h1>
        {isElsewhere ? (
          <p className="big">{texts.elsewhere}</p>
        ) : (
          <>
            <p className="big">{texts.offlineReturning}</p>
            {match && <p>{texts.offlineStill}</p>}
            <p className="soft">{texts.offlineSecret}</p>
          </>
        )}
      </div>
      <Button onPress={onRetry}>
        {isElsewhere ? texts.playHere : texts.retry}
      </Button>
    </Screen>
  );
}
