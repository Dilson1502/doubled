/**
 * @file Draw the frame that most screens share.
 */

import type {ReactElement, ReactNode} from 'react';

import {useLanguage} from '../i18n/index.ts';
import {Bar} from './bar.tsx';

interface Props {
  readonly children: ReactNode;
  /** Go on the left side of the bar. */
  readonly left?: ReactNode;
  readonly isDeep?: boolean;
  readonly isTight?: boolean;
  /** Add a way back on the left side of the bar. */
  readonly onBack?: (() => void) | undefined;
}

/**
 * Draw a column with the bar on top.
 * @return The screen.
 */
export function Screen({
  children,
  left,
  isDeep = false,
  isTight = false,
  onBack,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const names = ['screen'];
  if (isDeep) names.push('screen-deep');
  if (isTight) names.push('screen-tight');
  return (
    <main className={names.join(' ')}>
      <Bar>
        {onBack && (
          <button type="button" className="bar-back" onClick={onBack}>
            {texts.back}
          </button>
        )}
        {left}
      </Bar>
      {children}
    </main>
  );
}
