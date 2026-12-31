/**
 * @file Load the station and choose the game that the screens use.
 */

import {useEffect, useState} from 'react';
import type {ReactElement} from 'react';

import {App} from './app.tsx';
import type {Step} from './app.tsx';
import {fetchModelProvider, fetchStation} from './clients/backend.ts';
import {Screen} from './components/screen.tsx';
import {useLanguage} from './i18n/index.ts';
import type {ModelProvider, Station} from './protocol.ts';
import type {Game} from './services/game.ts';
import {OnlineGame} from './services/online_game.ts';
import {SimulatedGame} from './simulation/game.ts';
import {SCENES, isScene} from './simulation/scenes.ts';

const LIST = 'list';
/** Play against invented people, without a server. */
const DEMO = 'demo';
const INVITATION = '#join=';
/** Wait before asking again a server that does not answer. */
const RETRY_MS = 2000;

/**
 * Choose the first step of a player from the address.
 * @param scene Screen that the address asks for, or null.
 * @return The step.
 */
function readStep(scene: string | null): Step {
  if (scene === 'setup') return {name: 'setup'};
  if (scene === 'notice') return {name: 'join', key: 'K7QX'};
  if (location.hash.startsWith(INVITATION)) {
    const key = decodeURIComponent(location.hash.slice(INVITATION.length));
    return {name: 'join', key};
  }
  return {name: 'home'};
}

/**
 * Draw the list of the screens that can be opened on their own.
 * @return The list.
 */
function SceneList(): ReactElement {
  const {texts} = useLanguage();
  return (
    <Screen>
      <h1 className="title title-17">{texts.scenes}</h1>
      <ul className="scenes">
        {Object.keys(SCENES).map((name) => (
          <li key={name}>
            <a href={`/?scene=${name}`}>{name}</a>
          </li>
        ))}
      </ul>
    </Screen>
  );
}

/**
 * Draw the page once the station arrives.
 * @return The page.
 */
export function Start(): ReactElement {
  const {texts} = useLanguage();
  const [scene] = useState(() =>
    new URLSearchParams(location.search).get('scene'),
  );
  const [firstStep] = useState(() => readStep(scene));
  const [game, setGame] = useState<Game | null>(null);
  const [provider, setProvider] = useState<ModelProvider | null>(null);
  const [hasFailed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    let timer = 0;
    const open = async ([station, found]: [Station, ModelProvider]) => {
      setProvider(found);
      const name = scene !== null && isScene(scene) ? scene : null;
      if (name || scene === DEMO) {
        setGame(new SimulatedGame(station, name));
        return;
      }
      const online = new OnlineGame(station);
      await online.resume();
      if (controller.signal.aborted) online.stop();
      else setGame(online);
    };
    const load = () => {
      const {signal} = controller;
      Promise.all([fetchStation(signal), fetchModelProvider(signal)])
        .then(open)
        .catch(() => {
          if (controller.signal.aborted) return;
          setFailed(true);
          timer = window.setTimeout(load, RETRY_MS);
        });
    };
    load();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [scene]);

  if (scene === LIST) return <SceneList />;
  if (!game || !provider) {
    return (
      <Screen>
        <p className="big" role="status">
          {hasFailed ? texts.stationUnavailable : texts.connecting}
        </p>
      </Screen>
    );
  }
  return (
    <App
      provider={provider}
      game={game}
      firstStep={firstStep}
      startsTalking={scene?.startsWith('encounter') ?? false}
    />
  );
}
