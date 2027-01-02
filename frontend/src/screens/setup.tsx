/**
 * @file Let the host choose the AI and the lives.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Lives} from '../components/lives.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {RoomOptions} from '../protocol.ts';
import {MAX_LIVES, describeMatch} from '../services/match.ts';

const AIS = [0, 1] as const;
const LIVES = Array.from({length: MAX_LIVES}, (_, i) => i + 1);

interface Props {
  /** Start from these options, or from the usual ones. */
  readonly options: RoomOptions | null;
  /** Allow these amounts of AIs. An empty list allows all of them. */
  readonly allowedAis: ReadonlyArray<number>;
  readonly players: number;
  readonly onSave: (options: RoomOptions) => void;
  readonly onBack: () => void;
}

/**
 * Draw the options of the room.
 * @return The screen.
 */
export function Setup({
  options,
  allowedAis,
  players,
  onSave,
  onBack,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const [ais, setAis] = useState(options?.ais ?? 1);
  // Follow the rules until the host chooses the lives.
  const [chosen, setChosen] = useState<number | null>(options?.lives ?? null);
  const {enemies, rounds} = describeMatch(players, ais);
  const lives = chosen ?? enemies.length;
  let summary = texts.bothEnemies;
  if (enemies.length === 1) {
    summary = enemies[0] === 'ai' ? texts.onlyAi : texts.onlyImpostor;
  }

  return (
    <Screen isTight onBack={onBack}>
      <h1 className="title title-17">{texts.setupTitle}</h1>
      <section className="stack-8">
        <h2 className="subtitle">{texts.aiInGame}</h2>
        <div className="options options-2">
          {AIS.map((n) => (
            <button
              key={n}
              type="button"
              aria-pressed={ais === n}
              disabled={allowedAis.length > 0 && !allowedAis.includes(n)}
              onClick={() => setAis(n)}
            >
              <span>{n === 0 ? texts.withoutAi : texts.withAi}</span>
              <span className="option-art">
                {n > 0 && <Character color="ai" size={32} face="ai" />}
              </span>
            </button>
          ))}
        </div>
        <p className="hint">{texts.aiHint}</p>
      </section>
      <section className="stack-8">
        <h2 className="subtitle">{texts.livesPerPlayer}</h2>
        <div className="options options-3">
          {LIVES.map((n) => (
            <button
              key={n}
              type="button"
              aria-label={`${texts.livesPerPlayer}: ${n}`}
              aria-pressed={lives === n}
              onClick={() => setChosen(n)}
            >
              <span>{n}</span>
              <Lives lives={n} max={n} size={24} />
            </button>
          ))}
        </div>
        <p className="hint">{texts.livesHint}</p>
      </section>
      <section className="summary">
        <h2>{texts.yourGame}</h2>
        <dl>
          <dt>{texts.enemies}</dt>
          <dd>{summary}</dd>
          <dt>{texts.players}</dt>
          <dd>{texts.playersRange}</dd>
          <dt>{texts.rounds}</dt>
          <dd>{rounds}</dd>
        </dl>
        <p>{ais === 0 ? texts.noteWithoutAi : texts.noteWithAi}</p>
        <p>{texts.suggestedGroup}</p>
      </section>
      <Button onPress={() => onSave({ais, lives})}>{texts.save}</Button>
    </Screen>
  );
}
