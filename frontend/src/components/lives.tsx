/**
 * @file Draw the lives of this player as small televisions.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';

const FRAME = 'M1 -2h1v1h1v1h-1v-1h-1zM7 -2h1v1h-1v1h-1v-1h1zM0 0h9v10h-9z';
const SMILE = 'M2 3h2v2h-2zM5 3h2v2h-2zM3 6h3v1h-3z';
const CROSS = 'M2 3h1v1h-1zM4 3h1v1h-1zM3 4h1v1h-1zM2 5h1v1h-1zM4 5h1v1h-1z';
const RATIO = 1.3333;

interface Props {
  readonly lives: number;
  readonly max: number;
  readonly size?: number;
}

/**
 * Draw one television per life. The ones that are off are lost.
 * @return The lives.
 */
export function Lives({lives, max, size}: Props): ReactElement {
  const {texts} = useLanguage();
  const width = size ?? DEFAULT_SIZE;
  return (
    <div className="lives" role="img" aria-label={texts.yourLives(lives, max)}>
      {Array.from({length: Math.max(max, lives)}, (_, i) => (
        <svg
          key={i}
          width={width}
          height={width * RATIO}
          viewBox="0 -2 9 12"
          shapeRendering="crispEdges"
          aria-hidden="true"
        >
          <path d={FRAME} fill={i < lives ? '#ffc94a' : '#6a5bb0'} />
          <path d="M1 1h7v7h-7z" fill="#120d24" />
          <path
            d={i < lives ? SMILE : CROSS}
            fill={i < lives ? '#f4ecd8' : '#6a5bb0'}
          />
        </svg>
      ))}
    </div>
  );
}

const DEFAULT_SIZE = 22;
