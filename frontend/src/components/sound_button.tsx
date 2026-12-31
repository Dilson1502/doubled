/**
 * @file Silence the whole page with one touch, from any screen.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import {changeSound, useSound} from '../services/sound.ts';

const SPEAKER = 'M0 3h2v-1h1v-1h1v-1h1v9h-1v-1h-1v-1h-1v-1h-2z';
const WAVES = 'M6 3h1v3h-1zM7 1h1v1h1v5h-1v1h-1v-1h1v-5h-1z';
const CROSS = 'M6 3h1v1h-1zM8 3h1v1h-1zM7 4h1v1h-1zM6 5h1v1h-1zM8 5h1v1h-1z';

/**
 * Draw the button.
 * @return The button, which says what it will do.
 */
export function SoundButton(): ReactElement {
  const {texts} = useLanguage();
  const {isOn} = useSound();
  return (
    <button
      type="button"
      className="mute"
      aria-label={isOn ? texts.mute : texts.unmute}
      onClick={() => changeSound({isOn: !isOn})}
    >
      <svg
        width="27"
        height="27"
        viewBox="0 0 9 9"
        shapeRendering="crispEdges"
        aria-hidden="true"
      >
        <path d={SPEAKER} fill="#f4ecd8" />
        <path d={isOn ? WAVES : CROSS} fill={isOn ? '#ffc94a' : '#ff8d7d'} />
      </svg>
    </button>
  );
}
