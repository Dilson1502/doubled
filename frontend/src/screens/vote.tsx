/**
 * @file Accuse in secret, or wait without lives.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Clock, useTimeLeft} from '../components/clock.tsx';
import {Lives} from '../components/lives.tsx';
import {PersonPicker} from '../components/person_picker.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {EnemyRole} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {listInPlay} from '../services/match.ts';

const ROLE_COLORS = {impostor: '#ff6b57', ai: '#5fd4e8'};
const NO_VOTES: Readonly<Record<EnemyRole, string | null>> = {
  impostor: null,
  ai: null,
};

interface Props {
  readonly match: MatchState;
  readonly maxLives: number;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw one panel per enemy that the group still looks for.
 * @return The screen.
 */
export function Vote({match, maxLives, onAct}: Props): ReactElement {
  const {texts} = useLanguage();
  const [chosen, setChosen] = useState(NO_VOTES);
  const [isSaved, setSaved] = useState(false);
  const {own, votes} = match.view;
  const people = listInPlay(match).filter(({id}) => id !== own.character);

  const choose = (role: EnemyRole, id: string | null) => {
    const other = role === 'ai' ? 'impostor' : 'ai';
    setSaved(false);
    setChosen({
      ...chosen,
      [role]: id,
      // Never accuse the same character of both things.
      [other]: chosen[other] === id ? null : chosen[other],
    });
  };
  const save = () => {
    setSaved(true);
    onAct({type: 'vote', ...chosen});
  };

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
      <h1 className="title title-20">
        {votes.length > 1 ? texts.twoVotesTitle : texts.oneVoteTitle}
      </h1>
      {votes.map((role) => (
        <section key={role} className={`panel panel-${role}`}>
          <h2>{role === 'ai' ? texts.whoIsAi : texts.whoIsImpostor}</h2>
          <PersonPicker
            people={people}
            chosen={chosen[role]}
            color={ROLE_COLORS[role]}
            face={role}
            onChoose={(id) => choose(role, id)}
          />
          <button
            type="button"
            className="nobody"
            aria-pressed={chosen[role] === null}
            onClick={() => choose(role, null)}
          >
            {texts.nobody}
          </button>
        </section>
      ))}
      <p className="hint">{texts.voteHint}</p>
      <Button isDisabled={isSaved} onPress={save}>
        {isSaved ? texts.voteSaved : texts.confirm}
      </Button>
    </Screen>
  );
}

/**
 * Draw the same moment for a player without lives.
 * @return The screen.
 */
export function NoVote({match, maxLives}: Omit<Props, 'onAct'>): ReactElement {
  const {texts} = useLanguage();
  const left = useTimeLeft(match);
  return (
    <Screen
      left={
        <>
          <Clock match={match} />
          <Lives lives={0} max={maxLives} />
        </>
      }
    >
      <div className="centered stack-24">
        <Lives lives={0} max={maxLives} size={72} />
        <h1 className="title title-24 is-main">{texts.noLivesTitle}</h1>
        <p className="bigger">{texts.cannotVote}</p>
        <p className="still">{texts.stillPlaying}</p>
        <p className="soft">{texts.onlyYouKnow}</p>
      </div>
      <Button isDisabled>{texts.resultIn(left)}</Button>
    </Screen>
  );
}
