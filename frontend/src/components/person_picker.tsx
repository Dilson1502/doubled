/**
 * @file Choose one character among several.
 */

import type {CSSProperties, ReactElement} from 'react';

import type {Person} from '../services/match.ts';
import {Character} from './character.tsx';
import type {Face} from './character.tsx';

const SIZE = 44;
const BIG = 60;
const FEW = 6;

interface Props {
  readonly people: ReadonlyArray<Person>;
  readonly chosen: string | null;
  /** Color the frame of the chosen one. */
  readonly color: string;
  readonly face?: Face;
  /** Draw them bigger when they fit in two rows of three. */
  readonly isBig?: boolean;
  readonly onChoose: (id: string) => void;
}

/**
 * Draw a button per character, three or four in each row.
 * @return The buttons.
 */
export function PersonPicker({
  people,
  chosen,
  color,
  face = 'human',
  isBig = false,
  onChoose,
}: Props): ReactElement {
  const isSpacious = isBig && people.length <= FEW;
  return (
    <div
      className={isSpacious ? 'picker picker-big' : 'picker'}
      style={{'--chosen': color} as CSSProperties}
    >
      {people.map((person) => (
        <button
          key={person.id}
          type="button"
          aria-pressed={person.id === chosen}
          onClick={() => onChoose(person.id)}
        >
          <Character
            color={person.color}
            size={isSpacious ? BIG : SIZE}
            face={person.id === chosen ? face : 'human'}
          />
          <span>{person.name}</span>
        </button>
      ))}
    </div>
  );
}
