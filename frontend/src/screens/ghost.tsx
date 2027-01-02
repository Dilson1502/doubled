/**
 * @file Watch the match after being replaced, eliminated or expelled.
 */

import type {ReactElement} from 'react';

import {Answers} from '../components/answers.tsx';
import {Character} from '../components/character.tsx';
import {ChatLog} from '../components/chat.tsx';
import {Clock} from '../components/clock.tsx';
import {COLORS} from '../components/colors.ts';
import {PersonPicker} from '../components/person_picker.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {ChatLine} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {findCharacter, findOwn, listInPlay} from '../services/match.ts';

interface LineProps {
  readonly match: MatchState;
  readonly line: ChatLine;
  readonly texts: Texts;
  /** Say where it was said, to who sees the whole station. */
  readonly hasRoom: boolean;
}

/**
 * Draw a message with its author.
 * @return The message.
 */
function Line({match, line, texts, hasRoom}: LineProps): ReactElement {
  const {id, name, color} = findCharacter(match, line.character);
  const isAi = match.view.own.ais.includes(id);
  const place = hasRoom && line.room ? ` · ${texts.zones[line.room]}` : '';
  return (
    <p>
      <span style={{color: isAi ? 'var(--ai)' : COLORS[color]}}>
        {(isAi ? texts.asAi(name) : name) + place}
      </span>
      <br />
      {line.text}
    </p>
  );
}

interface Props {
  readonly match: MatchState;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw what happens and ask whom the group will accuse.
 * @return The screen.
 */
export function Ghost({match, onAct}: Props): ReactElement {
  const {texts} = useLanguage();
  const {own, chat} = match.view;
  const isReplaced = own.standing === 'replaced';
  const people = listInPlay(match).filter(({id}) => id !== own.character);
  const titles = {
    playing: texts.eliminatedTitle,
    replaced: texts.replacedTitle,
    eliminated: texts.eliminatedTitle,
    expelled: texts.expelledTitle,
  };
  const drawLines = (from: number, to?: number) =>
    chat
      .slice(from, to)
      .map((line, i) => (
        <Line
          key={from + i}
          match={match}
          line={line}
          texts={texts}
          hasRoom={!isReplaced}
        />
      ));
  return (
    <div className="ghost">
      <Screen isTight left={<Clock match={match} />}>
        <div className="ghost-top">
          <Character
            color={findOwn(match).color}
            size={72}
            face={isReplaced ? 'ai' : 'impostor'}
          />
          <div className="stack-8">
            <h1
              className={`title title-15 ${isReplaced ? 'is-ai' : 'is-impostor'}`}
            >
              {titles[own.standing]}
            </h1>
            <p>{isReplaced ? texts.replacedText : texts.eliminatedText}</p>
          </div>
        </div>
        <section className="box ghost-chat">
          <h2 className="hint">
            {isReplaced ? texts.whatCharacterSees : texts.whatHappens}
          </h2>
          <ChatLog className="ghost-log" count={chat.length}>
            {chat.length === 0 && <p className="hint">{texts.nothingYet}</p>}
            {drawLines(0, match.oldLines)}
            <Answers match={match} />
            {drawLines(match.oldLines)}
          </ChatLog>
        </section>
        <div className="ghost-question">
          <h2 className="subtitle">{texts.predict}</h2>
          <span>{texts.hits(match.hits)}</span>
        </div>
        <section className="panel">
          <PersonPicker
            people={people}
            chosen={match.prediction}
            color="#ffc94a"
            onChoose={(accused) => onAct({type: 'predict', accused})}
          />
        </section>
        <p className="hint">{texts.keepSecret}</p>
      </Screen>
    </div>
  );
}
