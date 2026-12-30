/**
 * @file Choose one character among several.
 */

import type {CSSProperties, ReactElement} from 'react';

import type {Person} from '../services/match.ts';
import {Character} from './character.tsx';
import type {Face} from './character.tsx';

const SIZE = 44;

interface Props {
  readonly people: ReadonlyArray<Person>;
  readonly chosen: string | null;
  /** Color the frame of the chosen one. */
  readonly color: string;
  readonly face?: Face;
  readonly onChoose: (id: string) => void;
}

/**
 * Draw a button per character, four in each row.
 * @return The buttons.
 */
export function PersonPicker({
  people,
  chosen,
  color,
  face = 'human',
  onChoose,
}: Props): ReactElement {
  return (
    <div className="picker" style={{'--chosen': color} as CSSProperties}>
      {people.map((person) => (
        <button
          key={person.id}
          type="button"
          aria-pressed={person.id === chosen}
          onClick={() => onChoose(person.id)}
        >
          <Character
            color={person.color}
            size={SIZE}
            face={person.id === chosen ? face : 'human'}
          />
          <span>{person.name}</span>
        </button>
      ))}
    </div>
  );
}
