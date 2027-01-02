/**
 * @file Discuss with everybody before the votes.
 */

import type {ReactElement} from 'react';

import {Answers} from '../components/answers.tsx';
import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {ChatForm, ChatLog} from '../components/chat.tsx';
import {Clock, useTimeLeft} from '../components/clock.tsx';
import {COLORS} from '../components/colors.ts';
import {Lives} from '../components/lives.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {findCharacter, listInPlay, listLines} from '../services/match.ts';

const SIZE = 48;
const SMALL = 36;
const MANY = 6;

interface Props {
  readonly match: MatchState;
  readonly maxLives: number;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw the table, the news and the messages.
 * @return The screen.
 */
export function Meeting({match, maxLives, onAct}: Props): ReactElement {
  const {texts} = useLanguage();
  const left = useTimeLeft(match);
  const own = match.view.own.character;
  const people = listInPlay(match);
  const lines = listLines(match, null);
  const eliminated = match.eliminated.map((id) =>
    id === own ? texts.you : findCharacter(match, id).name,
  );
  return (
    <div className="meeting">
      <Screen
        isTight
        left={
          <>
            <Clock match={match} />
            <Lives lives={match.view.own.lives} max={maxLives} />
          </>
        }
      >
        <h1 className="title title-20">{texts.meeting}</h1>
        {eliminated.length > 0 && (
          <p className="banner">{texts.wasEliminated(eliminated.join(', '))}</p>
        )}
        <Answers match={match} />
        {match.view.answers.length === 0 && (
          <div className="table">
            <ul>
              {people.map(({id, name, color}) => (
                <li key={id}>
                  <span>{id === own ? texts.you : name}</span>
                  <Character
                    color={color}
                    size={people.length > MANY ? SMALL : SIZE}
                  />
                </li>
              ))}
            </ul>
            <div className="table-top" />
            <div className="table-base" />
          </div>
        )}
        <ChatLog className="meeting-log" count={lines.length}>
          {lines.map((line, i) => {
            const {id, name, color} = findCharacter(match, line.character);
            return (
              <p key={i}>
                <span style={{color: COLORS[color]}}>
                  {id === own ? texts.you : name}
                </span>
                <br />
                {line.text}
              </p>
            );
          })}
        </ChatLog>
        {match.rejection && (
          <p className="alert" role="alert">
            {texts.rejections[match.rejection.code]}
          </p>
        )}
        <ChatForm
          placeholder={texts.accuse}
          rejection={match.rejection}
          onSend={(text) => onAct({type: 'talk', text})}
        />
        <Button isDisabled>{texts.voteIn(left)}</Button>
      </Screen>
    </div>
  );
}
