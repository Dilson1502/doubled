/**
 * @file Welcome the player and let them create or join a room.
 */

import {useState} from 'react';
import type {FormEvent, ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Logo} from '../components/logo.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Problem} from '../protocol.ts';

interface Props {
  readonly isSimulated: boolean;
  readonly problem: Problem | null;
  /** Say why the player is here, after their room closed on its own. */
  readonly wasClosed: boolean;
  readonly onCreate: () => void;
  readonly onJoin: (code: string) => void;
  readonly onManual: () => void;
}

/**
 * Draw the first screen.
 * @return The screen.
 */
export function Home({
  isSimulated,
  problem,
  wasClosed,
  onCreate,
  onJoin,
  onManual,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const [code, setCode] = useState('');

  const join = (event: FormEvent) => {
    event.preventDefault();
    if (code.trim()) onJoin(code.trim());
  };

  return (
    <Screen>
      <div className="stack-20">
        <h1 className="home-logo">
          <Logo />
        </h1>
        <p className="motto">{texts.motto}</p>
      </div>
      <div>
        <div className="home-pair">
          <Character color="yellow" size={128} />
          <Character color="yellow" size={128} face="ai" />
        </div>
        <div className="home-floor" />
      </div>
      <div className="stack-20">
        {(problem || wasClosed) && (
          <p className="alert" role="alert">
            {problem ? texts.problems[problem.code] : texts.roomClosed}
          </p>
        )}
        <Button onPress={onCreate}>{texts.createRoom}</Button>
        <form className="home-join" onSubmit={join}>
          <input
            className="field"
            aria-label={texts.roomCode}
            placeholder={texts.code}
            autoComplete="off"
            autoCapitalize="characters"
            spellCheck={false}
            value={code}
            onChange={(event) => setCode(event.target.value.toUpperCase())}
          />
          <Button tone="second" isSubmit>
            {texts.join}
          </Button>
        </form>
        <button type="button" className="link" onClick={onManual}>
          {texts.howToPlay}
        </button>
        {isSimulated && <p className="hint centered">{texts.demo}</p>}
      </div>
    </Screen>
  );
}
