/**
 * @file Reveal the topics of the match and what the impostor answered.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Screen} from '../components/screen.tsx';
import {getTopic, useLanguage} from '../i18n/index.ts';
import type {MatchEnded, RevealedTopic} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {findCharacter} from '../services/match.ts';

interface Props {
  readonly match: MatchState;
  readonly ending: MatchEnded;
  readonly onBack: () => void;
  readonly onRematch: () => void;
}

/**
 * Draw a panel for each round.
 * @return The screen.
 */
export function Topics({
  match,
  ending,
  onBack,
  onRematch,
}: Props): ReactElement {
  const {language, texts} = useLanguage();
  const found = ending.enemies.find(({role}) => role === 'impostor');
  const name = found ? findCharacter(match, found.character).name : '';

  const explain = ({impostor, group, named}: RevealedTopic) => {
    if (impostor === null) return null;
    const isSame = impostor === group;
    return (
      <>
        <p className={isSame ? 'topic-same' : 'topic-other'}>
          {isSame
            ? texts.hadSameTopic(name)
            : `${texts.gotTopic(name)} ${getTopic(impostor, language)}`}
        </p>
        <p className="hint">
          {named === null
            ? texts.namedNobody
            : texts.namedSomebody(findCharacter(match, named).name)}
        </p>
      </>
    );
  };

  return (
    <Screen isDeep isTight onBack={onBack}>
      <h1 className="title title-20 is-main">{texts.topicsTitle}</h1>
      <div className="stack-10">
        {ending.topics.map((topic) => {
          const isOther =
            topic.impostor !== null && topic.impostor !== topic.group;
          return (
            <section
              key={topic.round}
              className={`past-topic ${isOther ? 'is-other' : ''}`}
            >
              <h2 className="hint">{texts.roundNumber(topic.round)}</h2>
              <p>{getTopic(topic.group, language)}</p>
              {explain(topic)}
            </section>
          );
        })}
      </div>
      <Button onPress={onRematch}>{texts.rematch}</Button>
    </Screen>
  );
}
