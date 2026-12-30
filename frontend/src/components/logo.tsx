/**
 * @file Draw the name of the game, whose first and last letters are a person
 * and the AI that copies them.
 */

import type {ReactElement} from 'react';

const FIRST =
  'M1 -2h1v1h1v1h-1v-1h-1zM7 -2h1v1h-1v1h-1v-1h1zM0 0h8v1h1v8h-1v1h-8z';
const LAST =
  'M49 -2h1v1h1v1h-1v-1h-1zM55 -2h1v1h-1v1h-1v-1h1zM48 0h8v1h1v8h-1v1h-8z';
const LETTERS =
  'M11 0h5v1h1v8h-1v1h-5v-1h-1v-8h1zM12 2h3v6h-3zM18 0h2v8h3v-8h2v9h-1v1h-5' +
  'v-1h-1zM26 0h6v1h1v3h-1v1h1v4h-1v1h-6zM28 2h3v2h-3zM28 6h3v2h-3zM34 0h2v8' +
  'h4v2h-6zM41 0h6v2h-4v2h3v2h-3v2h4v2h-6z';

/**
 * Draw the logo as wide as its container.
 * @return The logo.
 */
export function Logo(): ReactElement {
  return (
    <svg
      className="logo"
      viewBox="0 -2 57 12"
      shapeRendering="crispEdges"
      role="img"
      aria-label="Doubled"
    >
      <path d={FIRST + LAST} fill="#ffc94a" />
      <path d="M2 2h5v6h-5zM50 2h5v6h-5z" fill="#120d24" />
      <path d="M3 3h1v2h-1zM5 3h1v2h-1zM3 6h3v1h-3z" fill="#f4ecd8" />
      <path d={LETTERS} fill="#f4ecd8" fillRule="evenodd" />
      <path d="M51 4h1v1h-1zM53 4h1v1h-1zM51 6h3v1h-3z" fill="#5fd4e8" />
    </svg>
  );
}
