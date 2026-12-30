/**
 * @file Draw the buttons.
 */

import type {ReactElement, ReactNode} from 'react';

interface Props {
  readonly children: ReactNode;
  readonly tone?: 'main' | 'second' | 'repair' | 'danger' | 'outline';
  readonly isSmall?: boolean;
  readonly isWide?: boolean;
  readonly isDisabled?: boolean;
  /** Send the form around it instead of running `onPress`. */
  readonly isSubmit?: boolean;
  readonly onPress?: () => void;
}

/**
 * Draw a button with the letters of the titles.
 * @return The button.
 */
export function Button({
  children,
  tone = 'main',
  isSmall = false,
  isWide = false,
  isDisabled = false,
  isSubmit = false,
  onPress,
}: Props): ReactElement {
  const names = ['button', `button-${tone}`];
  if (isSmall) names.push('button-small');
  if (isWide) names.push('button-wide');
  return (
    <button
      type={isSubmit ? 'submit' : 'button'}
      className={names.join(' ')}
      disabled={isDisabled}
      onClick={onPress}
    >
      {children}
    </button>
  );
}
