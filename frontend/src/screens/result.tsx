/**
 * @file Tell whom the group accused, and what it cost to this player.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Clock, useTimeLeft} from '../components/clock.tsx';
import {Lives} from '../components/lives.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {EnemyRole, Tally} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {findCharacter} from '../services/match.ts';

// Show first the vote for the AI, as in the design.
const ORDER: ReadonlyArray<EnemyRole> = ['ai', 'impostor'];

/**
 * Write what a vote decided.
 * @param role What the group was looking for.
 * @param name Name of the accused, or null.
 * @param isRight Whether the group was right.
 * @param texts Texts of the page.
 * @return Two sentences.
 */
function explainVote(
  role: EnemyRole,
  name: string | null,
  isRight: boolean,
  texts: Texts,
): [string, string] {
  const isAi = role === 'ai';
  if (name === null) {
    const title = isAi ? texts.noAccusationAi : texts.noAccusationImpostor;
    return [title, texts.noAccusationNext];
  }
  if (!isRight) {
    const title = isAi ? texts.isNotAi(name) : texts.isNotImpostor(name);
    return [title, texts.nobodyLeaves];
  }
  return isAi
    ? [texts.wasAi(name), texts.wasAiNext(name)]
    : [texts.wasImpostor(name), texts.wasImpostorNext(name)];
}

interface CardProps {
  readonly match: MatchState;
  readonly role: EnemyRole;
  readonly tally: Tally;
}

/**
 * Draw the result of one of the votes.
 * @return The card.
 */
function Card({match, role, tally}: CardProps): ReactElement {
  const {texts} = useLanguage();
  const accused = tally.accused ? findCharacter(match, tally.accused) : null;
  const isRight = tally.is_right === true;
  const [title, next] = explainVote(
    role,
    accused?.name ?? null,
    isRight,
    texts,
  );
  const counts = Object.values(tally.votes);
  const total = counts.reduce((sum, n) => sum + n, tally.nobody);
  return (
    <section className={`panel panel-${role} verdict`}>
      {accused && (
        <Character
          color={accused.color}
          size={72}
          face={isRight ? role : 'human'}
        />
      )}
      <div className="stack-6">
        <h2 className="verdict-title">{title}</h2>
        <p>{next}</p>
        {accused && (
          <p className="hint">
            {texts.votesOf(tally.votes[accused.id] ?? 0, total)}
          </p>
        )}
      </div>
    </section>
  );
}

interface Props {
  readonly match: MatchState;
  readonly maxLives: number;
}

/**
 * Draw the result of the votes.
 * @return The screen.
 */
export function Result({match, maxLives}: Props): ReactElement {
  const {texts} = useLanguage();
  const left = useTimeLeft(match);
  const {lives} = match.view.own;
  const hasLost = lives < match.livesBeforeVote;
  const kept = lives > 0 ? texts.livesKept : texts.livesNone;
  return (
    <Screen
      left={
        <>
          <Clock match={match} />
          <Lives lives={lives} max={maxLives} />
        </>
      }
    >
      <h1 className="title title-20">{texts.resultTitle}</h1>
      {ORDER.map((role) => {
        const tally = match.votes?.[role];
        return tally ? (
          <Card key={role} match={match} role={role} tally={tally} />
        ) : null;
      })}
      <section className="box own-lives">
        <Lives lives={lives} max={maxLives} size={44} />
        <p>{hasLost ? texts.lifeLost(lives) : kept}</p>
        <p className="hint">{texts.onlyYouSee}</p>
      </section>
      <Button isDisabled>{texts.continuesIn(left)}</Button>
    </Screen>
  );
}
