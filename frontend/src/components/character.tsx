/**
 * @file Draw a character, whose head is a television.
 */

import type {ReactElement} from 'react';

import type {Color} from '../protocol.ts';
import {COLORS} from './colors.ts';

/** Say what the screen of the head shows. */
export type Face = 'human' | 'ai' | 'impostor';

const FACES: Readonly<Record<Face, {color: string; eyes: string}>> = {
  human: {color: '#f4ecd8', eyes: 'M4 5h2v3h-2zM8 5h2v3h-2z'},
  ai: {color: '#5fd4e8', eyes: 'M4 6h2v1h-2zM8 6h2v1h-2z'},
  impostor: {color: '#ff6b57', eyes: 'M4 6h2v2h-2zM8 6h2v2h-2z'},
};
const BODY =
  'M4 0h1v1h-1zM11 0h1v1h-1zM5 1h1v1h-1zM10 1h1v1h-1zM1 2h14v10h-14z' +
  'M4 12h8v5h-8zM2 13h1v3h-1zM13 13h1v3h-1zM4 17h3v3h-3zM9 17h3v3h-3z';
const SCREEN = 'M2 3h10v8h-10zM13 4h1v1h-1zM13 6h1v1h-1zM4 14h8v1h-8z';
const MOUTH = 'M5 9h4v1h-4z';
const RATIO = 1.25;

interface Props {
  /** Name a player's color, or use the one of the AI before it has a body. */
  readonly color: Color | 'ai';
  readonly size: number;
  readonly face?: Face;
}

/**
 * Draw the character.
 * @return The drawing. The name next to it describes it.
 */
export function Character({color, size, face = 'human'}: Props): ReactElement {
  const {color: light, eyes} = FACES[face];
  return (
    <svg
      className="character"
      width={size}
      height={size * RATIO}
      viewBox="0 0 16 20"
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <path d={BODY} fill={color === 'ai' ? FACES.ai.color : COLORS[color]} />
      <path d={SCREEN} fill="#120d24" />
      <path d={eyes + MOUTH} fill={light} />
    </svg>
  );
}
