/**
 * @file Draw a row that opens another screen.
 */

import type {ReactElement} from 'react';

const ARROW = 'M2 0h1v1h1v1h1v1h1v1h-1v1h-1v1h-1v1h-1v-2h1v-1h1v-1h-1v-1h-1z';

interface Props {
  readonly label: string;
  readonly onPress: () => void;
}

/**
 * Draw the row.
 * @return A button as wide as the screen.
 */
export function Row({label, onPress}: Props): ReactElement {
  return (
    <button type="button" className="row" onClick={onPress}>
      <span>{label}</span>
      <svg
        width="14"
        height="14"
        viewBox="0 0 7 7"
        shapeRendering="crispEdges"
        aria-hidden="true"
      >
        <path d={ARROW} fill="#ffc94a" />
      </svg>
    </button>
  );
}
