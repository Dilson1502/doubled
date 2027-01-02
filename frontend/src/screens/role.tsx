/**
 * @file Tell the player their role when the match starts.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {PlayerView} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {findOwn} from '../services/match.ts';

/**
 * Choose the goal of a player.
 * @param view What the player sees.
 * @param texts Texts of the page.
 * @return The sentence.
 */
function explainGoal(view: PlayerView, texts: Texts): string {
  const hasAi = view.votes.includes('ai');
  if (view.own.role === 'impostor') {
    return hasAi
      ? texts.impostorGoalBoth(view.rounds)
      : texts.impostorGoalAlone(view.rounds);
  }
  if (!hasAi) return texts.crewGoalImpostor(view.rounds);
  return view.votes.includes('impostor')
    ? texts.crewGoalBoth(view.rounds)
    : texts.crewGoalAi(view.rounds);
}

interface Props {
  readonly match: MatchState;
  readonly onContinue: () => void;
}

/**
 * Draw the role, the goal and what the others do.
 * @return The screen.
 */
export function Role({match, onContinue}: Props): ReactElement {
  const {texts} = useLanguage();
  const {view} = match;
  const isImpostor = view.own.role === 'impostor';
  return (
    <Screen isDeep>
      <div className="centered stack-20">
        <p className="role-lead">{texts.youAre}</p>
        <h1
          className={`title title-28 ${isImpostor ? 'is-impostor' : 'is-main'}`}
        >
          {isImpostor ? texts.impostor : texts.crew}
        </h1>
        <Character
          color={findOwn(match).color}
          size={160}
          face={isImpostor ? 'impostor' : 'human'}
        />
        <p className="role-goal">{explainGoal(view, texts)}</p>
        {view.other_topics > 0 && (
          <p className="soft">
            {texts.topicWarning(view.other_topics, view.rounds)}
          </p>
        )}
      </div>
      <div className="cards">
        {isImpostor && (
          <div>
            <h2 className="is-main">{texts.crew}</h2>
            <p>{texts.crewDoes}</p>
          </div>
        )}
        {!isImpostor && view.votes.includes('impostor') && (
          <div>
            <h2 className="is-impostor">{texts.impostor}</h2>
            <p>{texts.impostorDoes}</p>
          </div>
        )}
        {view.votes.includes('ai') && (
          <div>
            <h2 className="is-ai">{texts.ai}</h2>
            <p>{texts.aiDoes}</p>
          </div>
        )}
      </div>
      <Button onPress={onContinue}>{texts.understood}</Button>
    </Screen>
  );
}
