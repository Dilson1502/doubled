/**
 * @file Reveal the enemies and who won.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {MatchEnded, Problem, RevealedEnemy} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {findCharacter} from '../services/match.ts';
import {Topics} from './topics.tsx';

const SIZE = 80;
const SMALL = 60;
const SHOWN_LINES = 3;

/**
 * Choose the title and its color.
 * @param ending The end of the match.
 * @param texts Texts of the page.
 * @return The title and the class of its color.
 */
function nameWinner(ending: MatchEnded, texts: Texts): [string, string] {
  if (ending.crew_has_won) return [texts.crewWins, 'is-main'];
  const winners = ending.enemies.filter((enemy) => enemy.has_won);
  const hasAi = winners.some(({role}) => role === 'ai');
  const hasImpostor = winners.some(({role}) => role === 'impostor');
  if (hasAi && hasImpostor) return [texts.bothWin, 'is-main'];
  if (hasAi) return [texts.aiWins, 'is-ai'];
  if (hasImpostor) return [texts.impostorWins, 'is-impostor'];
  return [texts.nobodyWins, 'is-main'];
}

/**
 * Tell how an enemy ended.
 * @param enemy The enemy.
 * @param texts Texts of the page.
 * @return The sentence.
 */
function explainEnd(enemy: RevealedEnemy, texts: Texts): string {
  if (enemy.expelled_round !== null) {
    return texts.expelledIn(enemy.expelled_round);
  }
  return enemy.has_won ? texts.neverFound : texts.leftBefore;
}

interface Props {
  readonly match: MatchState;
  readonly ending: MatchEnded;
  readonly problem: Problem | null;
  readonly onRematch: () => void;
}

/**
 * Draw the end of the match.
 * @return The screen.
 */
export function Ending({
  match,
  ending,
  problem,
  onRematch,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const [isCopied, setCopied] = useState(false);
  const [hasTopics, setTopics] = useState(false);
  const [title, color] = nameWinner(ending, texts);
  const {enemies} = ending;

  const share = async () => {
    // Leave out the names: only the result and the address go out.
    const text = `Doubled: ${title}. ${texts.motto}`;
    const url = new URL('/', location.href).href;
    try {
      if ('share' in navigator) {
        await navigator.share({title: 'Doubled', text, url});
      } else {
        await (navigator as Navigator).clipboard.writeText(`${text} ${url}`);
        setCopied(true);
      }
    } catch {
      // Ignore it: the player closed the menu, or the browser refused.
    }
  };

  if (hasTopics) {
    return (
      <Topics
        match={match}
        ending={ending}
        onBack={() => setTopics(false)}
        onRematch={onRematch}
      />
    );
  }

  return (
    <Screen isDeep>
      <h1 className={`title title-22 ${color}`}>{title}</h1>
      <div
        className="revealed"
        style={{gridTemplateColumns: `repeat(${enemies.length}, 1fr)`}}
      >
        {enemies.map((enemy) => {
          const person = findCharacter(match, enemy.character);
          return (
            <section
              key={enemy.character}
              className={`panel panel-${enemy.role}`}
            >
              <Character
                color={person.color}
                size={enemies.length > 2 ? SMALL : SIZE}
                face={enemy.role}
              />
              <h2>{person.name}</h2>
              <p className="revealed-role">
                {enemy.role === 'ai' ? texts.wasTheAi : texts.impostor}
              </p>
              <p className="revealed-end">{explainEnd(enemy, texts)}</p>
            </section>
          );
        })}
      </div>
      {enemies
        .filter((enemy) => enemy.role === 'ai')
        .map((enemy) => {
          const {name} = findCharacter(match, enemy.character);
          return (
            <section key={enemy.character} className="written">
              <h2>{texts.whatAiWrote(name)}</h2>
              {enemy.lines.slice(-SHOWN_LINES).map((line, i) => (
                <p key={i} className="written-line">
                  {line.text}
                </p>
              ))}
              {enemy.replaced_round !== null && (
                <p className="soft">
                  {texts.replacedIn(name, enemy.replaced_round)}
                </p>
              )}
            </section>
          );
        })}
      <div className="stack-18">
        {problem && (
          <p className="alert" role="alert">
            {texts.problems[problem.code]}
          </p>
        )}
        {ending.topics.length > 0 && (
          <Button tone="repair" onPress={() => setTopics(true)}>
            {texts.seeTopics}
          </Button>
        )}
        <Button onPress={onRematch}>{texts.rematch}</Button>
        <Button tone="second" onPress={() => void share()}>
          {isCopied ? texts.shared : texts.share}
        </Button>
      </div>
    </Screen>
  );
}
