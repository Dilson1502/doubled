/**
 * @file Show whom each character named for the topic of the round. It never
 * says the topic.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {MatchState} from '../services/game.ts';
import {findCharacter} from '../services/match.ts';
import {Character} from './character.tsx';
import {COLORS} from './colors.ts';

const SIZE = 28;
const ARROW = 'M2 0h1v1h1v1h1v1h1v1h-1v1h-1v1h-1v1h-1v-2h1v-1h1v-1h-1v-1h-1z';

/**
 * Draw the answers in two columns.
 * @return The answers, or null when there are none.
 */
export function Answers({
  match,
}: {
  readonly match: MatchState;
}): ReactElement | null {
  const {texts} = useLanguage();
  const {answers, own} = match.view;
  if (answers.length === 0) return null;
  const write = (id: string) => {
    const {name, color} = findCharacter(match, id);
    return (
      <span style={{color: COLORS[color]}}>
        {id === own.character ? texts.you : name}
      </span>
    );
  };
  return (
    <section className="answers">
      <div className="answers-title">
        <h2>{texts.whoNamedWhom}</h2>
        <span>{texts.askWhy}</span>
      </div>
      <ul>
        {answers.map(({character, named}) => (
          <li key={character}>
            <Character
              color={findCharacter(match, character).color}
              size={SIZE}
            />
            {write(character)}
            <span className="only-heard">{texts.named}</span>
            <svg
              width="14"
              height="14"
              viewBox="0 0 7 7"
              shapeRendering="crispEdges"
              aria-hidden="true"
            >
              <path d={ARROW} fill="#f4ecd8" />
            </svg>
            {named === null ? (
              <span className="soft">{texts.noAnswer}</span>
            ) : (
              write(named)
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
