/**
 * @file Let the player choose how the game sounds.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import {playCue} from '../services/cues.ts';
import {changeSound, useSound} from '../services/sound.ts';

const PERCENT = 100;
const STEP = 5;

interface SwitchProps {
  readonly label: string;
  readonly isOn: boolean;
  readonly onChange: (isOn: boolean) => void;
}

/**
 * Draw a row that turns something on and off.
 * @return The row.
 */
function Switch({label, isOn, onChange}: SwitchProps): ReactElement {
  const {texts} = useLanguage();
  return (
    <button
      type="button"
      className="row"
      aria-pressed={isOn}
      onClick={() => onChange(!isOn)}
    >
      <span>{label}</span>
      <span className={isOn ? 'switch is-on' : 'switch'}>
        {isOn ? texts.on : texts.off}
      </span>
    </button>
  );
}

/**
 * Draw the settings of the sound. The bar has the button that silences it.
 * @return The controls.
 */
export function SoundControls(): ReactElement {
  const {texts} = useLanguage();
  const {volume, hasHeadphones} = useSound();
  return (
    <section className="stack-8">
      <label className="row volume">
        <span>{texts.volume}</span>
        <input
          type="range"
          min={0}
          max={PERCENT}
          step={STEP}
          value={Math.round(volume * PERCENT)}
          onChange={(event) => {
            // Turn the sound on too: whoever moves it wants to hear it.
            const value = Number(event.target.value) / PERCENT;
            changeSound({volume: value, isOn: true});
            playCue('ready');
          }}
        />
      </label>
      <Switch
        label={texts.headphones}
        isOn={hasHeadphones}
        onChange={(value) => changeSound({hasHeadphones: value})}
      />
      <p className="hint">{texts.headphonesHint}</p>
    </section>
  );
}
