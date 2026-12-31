/**
 * @file Offer help and settings at any moment, while the match goes on.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Clock} from '../components/clock.tsx';
import {Row} from '../components/row.tsx';
import {Screen} from '../components/screen.tsx';
import {SoundControls} from '../components/sound_controls.tsx';
import {LANGUAGES, setLanguage, useLanguage} from '../i18n/index.ts';
import type {MatchState} from '../services/game.ts';

interface Props {
  readonly match: MatchState | null;
  readonly hasSeat: boolean;
  readonly onManual: () => void;
  readonly onVideos: () => void;
  readonly onPrivacy: () => void;
  readonly onLeave: () => void;
  readonly onClose: () => void;
}

/**
 * Draw the help and the settings of this player.
 * @return The screen.
 */
export function Help({
  match,
  hasSeat,
  onManual,
  onVideos,
  onPrivacy,
  onLeave,
  onClose,
}: Props): ReactElement {
  const {language, texts} = useLanguage();
  const [isLeaving, setLeaving] = useState(false);

  return (
    <Screen isTight left={match && <Clock match={match} />}>
      <h1 className="title title-17">{texts.helpTitle}</h1>
      {match && <p className="goes-on">{texts.gameGoesOn}</p>}
      <section className="stack-10">
        <h2 className="subtitle">{texts.language}</h2>
        <div className="big-languages">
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
        <p className="hint">{texts.languageHint}</p>
      </section>
      <section className="stack-8">
        <h2 className="subtitle">{texts.howToPlay}</h2>
        <Row label={texts.manual} onPress={onManual} />
        <Row label={texts.videos} onPress={onVideos} />
      </section>
      <SoundControls />
      <section className="stack-8">
        <Row label={texts.privacy} onPress={onPrivacy} />
        {hasSeat && (
          <button
            type="button"
            className="row is-impostor"
            onClick={isLeaving ? onLeave : () => setLeaving(true)}
          >
            {isLeaving ? texts.leaveForSure : texts.leaveGame}
          </button>
        )}
      </section>
      <Button onPress={onClose}>
        {hasSeat ? texts.backToGame : texts.back}
      </Button>
    </Screen>
  );
}
