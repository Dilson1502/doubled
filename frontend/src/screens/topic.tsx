/**
 * @file Answer the topic of the round with the name of a friend.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Clock} from '../components/clock.tsx';
import {Lives} from '../components/lives.tsx';
import {PersonPicker} from '../components/person_picker.tsx';
import {Screen} from '../components/screen.tsx';
import {getTopic, useLanguage} from '../i18n/index.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {findCharacter, findOwn, listOthers} from '../services/match.ts';

const CHOSEN = '#ffc94a';

interface Props {
  readonly match: MatchState;
  readonly maxLives: number;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw the topic and the friends. The screen looks the same for everybody, so
 * that a glance at it does not give the impostor away: only two texts change.
 * @return The screen.
 */
export function Topic({match, maxLives, onAct}: Props): ReactElement {
  const {language, texts} = useLanguage();
  const {own} = match.view;
  const [chosen, setChosen] = useState(own.topic_answer);
  const isSaved = chosen !== null && chosen === own.topic_answer;
  let note = texts.topicOfGroup;
  if (own.role === 'impostor') {
    note = own.has_other_topic ? texts.topicIsDifferent : texts.topicIsSame;
  }
  return (
    <Screen
      isTight
      left={
        <>
          <Clock match={match} />
          <Lives lives={own.lives} max={maxLives} />
        </>
      }
    >
      <div className="stack-14">
        <h1 className="title title-15 soft">{texts.topicTitle}</h1>
        <p className="topic">{own.topic && getTopic(own.topic, language)}</p>
        <p className="topic-note">{note}</p>
      </div>
      <section className="stack-10">
        <h2 className="subtitle">{texts.pickFriend}</h2>
        <PersonPicker
          isBig
          people={listOthers(match)}
          chosen={chosen}
          color={CHOSEN}
          onChoose={setChosen}
        />
      </section>
      <div className="stack-12">
        <p className="hint topic-together">{texts.answersTogether}</p>
        <Button
          tone={isSaved ? 'repair' : 'main'}
          isDisabled={chosen === null}
          onPress={() => {
            if (chosen) onAct({type: 'answer_topic', named: chosen});
          }}
        >
          {isSaved ? texts.done : texts.confirm}
        </Button>
      </div>
    </Screen>
  );
}

/**
 * Draw the same moment for somebody replaced, who sees the answer of the AI.
 * @return The screen.
 */
function ReplacedTopic({match}: {readonly match: MatchState}): ReactElement {
  const {language, texts} = useLanguage();
  // Keep it in this page: nobody else may know it, not even the server.
  const [guess, setGuess] = useState<string | null>(null);
  const {own} = match.view;
  return (
    <Screen isTight left={<Clock match={match} />}>
      <div className="ghost-top">
        <Character color={findOwn(match).color} size={72} face="ai" />
        <h1 className="title title-15 is-ai">{texts.replacedTitle}</h1>
      </div>
      <section className="panel panel-ai topic-panel">
        <p className="hint">{texts.topicOfCharacter}</p>
        <p className="topic-text">
          {own.topic && getTopic(own.topic, language)}
        </p>
        <p className="is-ai" role="status">
          {own.topic_answer === null
            ? texts.aiIsThinking
            : texts.aiNamed(findCharacter(match, own.topic_answer).name)}
        </p>
      </section>
      <section className="stack-10">
        <h2 className="subtitle">{texts.whomWouldYouName}</h2>
        <PersonPicker
          isBig
          people={listOthers(match)}
          chosen={guess}
          color={CHOSEN}
          onChoose={setGuess}
        />
      </section>
      <p className="hint">
        {texts.onlyYouSeeAnswer} {texts.keepSecret}
      </p>
    </Screen>
  );
}

/**
 * Draw the same moment for somebody out of the match, who sees both topics.
 * @return The screen.
 */
function OutTopic({match}: {readonly match: MatchState}): ReactElement {
  const {language, texts} = useLanguage();
  const {own, characters} = match.view;
  const inPlay = characters.filter(({status}) => status === 'in_play');
  const crew = inPlay.filter(({id}) => id !== own.impostor);
  const impostor = inPlay.find(({id}) => id === own.impostor);
  const topics = own.both_topics;
  return (
    <Screen isTight left={<Clock match={match} />}>
      <div className="ghost-top">
        <div className="is-out">
          <Character color={findOwn(match).color} size={72} />
        </div>
        <div className="stack-8">
          <h1 className="title title-15 is-impostor">
            {own.standing === 'expelled'
              ? texts.expelledTitle
              : texts.eliminatedTitle}
          </h1>
          <p>{texts.youSeeBothTopics}</p>
        </div>
      </div>
      {topics && (
        <section className="panel panel-main topic-panel">
          <p className="hint">{texts.groupTopic}</p>
          <p className="topic-text">{getTopic(topics.group, language)}</p>
          <div className="topic-people">
            {crew.map(({id, color}) => (
              <Character
                key={id}
                color={color}
                size={36}
                face={own.ais.includes(id) ? 'ai' : 'human'}
              />
            ))}
          </div>
        </section>
      )}
      {topics?.impostor && impostor && (
        <section className="panel panel-impostor topic-panel">
          <p className="hint">{texts.impostorTopic}</p>
          <p className="topic-text">{getTopic(topics.impostor, language)}</p>
          <div className="topic-people">
            <Character color={impostor.color} size={36} face="impostor" />
          </div>
        </section>
      )}
      <p className="soft">{texts.keepSecret}</p>
    </Screen>
  );
}

/**
 * Draw the topic for somebody who cannot answer it.
 * @return The screen.
 */
export function GhostTopic({
  match,
}: {
  readonly match: MatchState;
}): ReactElement {
  return match.view.own.standing === 'replaced' ? (
    <ReplacedTopic match={match} />
  ) : (
    <OutTopic match={match} />
  );
}
