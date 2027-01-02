/**
 * @file Choose what to show: the way into a room, the match, or the help over
 * any of them.
 */

import {useEffect, useState, useSyncExternalStore} from 'react';
import type {ReactElement} from 'react';

import {HelpContext} from './components/bar.tsx';
import {ClosingNotice} from './components/closing_notice.tsx';
import {useSounds} from './components/use_sounds.ts';
import {useLanguage} from './i18n/index.ts';
import {Manual, Videos} from './manual/index.tsx';
import type {ModelProvider, RoomOptions} from './protocol.ts';
import {Help} from './screens/help.tsx';
import {Home} from './screens/home.tsx';
import {Interview} from './screens/interview.tsx';
import {Lobby} from './screens/lobby.tsx';
import {Match} from './screens/match.tsx';
import {Notice, Privacy} from './screens/notice.tsx';
import {Offline} from './screens/offline.tsx';
import {Quota} from './screens/quota.tsx';
import {Setup} from './screens/setup.tsx';
import type {Game} from './services/game.ts';
import {isInterviewPending} from './services/match.ts';

/** Say where a player without a seat is. */
export type Step =
  | {readonly name: 'home'}
  | {readonly name: 'setup'}
  | {readonly name: 'create'; readonly options: RoomOptions}
  | {readonly name: 'join'; readonly key: string};

type Overlay = 'help' | 'manual' | 'videos' | 'privacy';

const HOME: Step = {name: 'home'};

interface Props {
  readonly game: Game;
  readonly provider: ModelProvider;
  readonly firstStep?: Step;
  /** Open the conversation instead of the map, to look at that screen. */
  readonly startsTalking?: boolean;
}

/**
 * Draw the way into a room, for a player without a seat.
 * @return The screen.
 */
function Entrance({
  game,
  provider,
  step,
  onStep,
  onManual,
}: {
  readonly game: Game;
  readonly provider: ModelProvider;
  readonly step: Step;
  readonly onStep: (step: Step) => void;
  readonly onManual: () => void;
}): ReactElement {
  const {language} = useLanguage();
  const {isSimulated, problem, wasClosed} = game.getState();
  const goHome = () => {
    game.dismissProblem();
    onStep(HOME);
  };
  // Go home from any step when the room closes.
  const hasLostRoom = wasClosed || problem?.code === 'no_session';
  if (step.name === 'home' || hasLostRoom) {
    return (
      <Home
        isSimulated={isSimulated}
        problem={problem}
        wasClosed={wasClosed}
        onCreate={() => {
          game.dismissProblem();
          onStep({name: 'setup'});
        }}
        onJoin={(key) => {
          game.dismissProblem();
          onStep({name: 'join', key});
        }}
        onManual={onManual}
      />
    );
  }
  if (step.name === 'setup') {
    return (
      <Setup
        options={null}
        allowedAis={[]}
        players={0}
        onSave={(options) => onStep({name: 'create', options})}
        onBack={goHome}
      />
    );
  }
  const accept = (name: string) => {
    if (step.name === 'create') game.createRoom(name, language, step.options);
    else game.joinRoom(name, language, step.key);
  };
  return (
    <Notice
      provider={provider}
      problem={problem}
      onAccept={accept}
      onBack={goHome}
    />
  );
}

/**
 * Draw the waiting room and what can happen in it.
 * @return The screen.
 */
function WaitingRoom({
  game,
  onLeave,
}: {
  readonly game: Game;
  readonly onLeave: () => void;
}): ReactElement | null {
  const [isChanging, setChanging] = useState(false);
  const {inviteToken, lobby, problem} = game.getState();
  if (!lobby) return null;
  if (problem?.quota) {
    return (
      <Quota
        quota={problem.quota}
        onPlayWithoutAi={() => {
          game.changeOptions({...lobby.options, ais: 0});
          game.start();
        }}
        onWait={game.dismissProblem}
      />
    );
  }
  if (isInterviewPending(lobby)) {
    return <Interview problem={problem} onSend={game.sendInterview} />;
  }
  if (isChanging) {
    return (
      <Setup
        options={lobby.options}
        allowedAis={lobby.allowed_ais}
        players={lobby.seats.length}
        onSave={(options) => {
          game.changeOptions(options);
          setChanging(false);
        }}
        onBack={() => setChanging(false)}
      />
    );
  }
  return (
    <Lobby
      lobby={lobby}
      inviteToken={inviteToken}
      problem={problem}
      onChange={() => setChanging(true)}
      onStart={game.start}
      onLeave={onLeave}
    />
  );
}

/**
 * Draw the whole page.
 * @return The page.
 */
export function App({
  game,
  provider,
  firstStep = HOME,
  startsTalking = false,
}: Props): ReactElement {
  const {language} = useLanguage();
  const state = useSyncExternalStore(game.subscribe, game.getState);
  const [step, setStep] = useState(firstStep);
  // Stack them, so that closing the manual goes back to the help.
  const [overlays, setOverlays] = useState<ReadonlyArray<Overlay>>([]);
  const {closesAtMs, link, lobby, match, station} = state;
  const isConnected = link === 'open';
  const hasSeat = lobby !== null || match !== null;
  const overlay = overlays.at(-1);
  useSounds(state);

  useEffect(() => {
    document.documentElement.lang = language;
    // Tell only the server: the other players never know.
    if (hasSeat) game.act({type: 'set_language', language});
  }, [game, hasSeat, language]);

  const open = (name: Overlay) => setOverlays([...overlays, name]);
  const close = () => setOverlays(overlays.slice(0, -1));
  const leave = () => {
    game.leave();
    setStep(HOME);
    setOverlays([]);
  };

  let current;
  if (match && station) {
    current = (
      <Match
        // Forget everything that belongs to another match.
        key={match.view.own.character + (match.ending ? ' end' : '')}
        station={station}
        match={match}
        // Show one lost life at least when this page did not see the room.
        maxLives={lobby?.options.lives ?? Math.max(1, match.view.own.lives)}
        problem={state.problem}
        startsTalking={startsTalking}
        onAct={game.act}
        onClose={game.closeMatch}
      />
    );
  } else if (lobby) {
    current = <WaitingRoom game={game} onLeave={leave} />;
  } else {
    current = (
      <Entrance
        game={game}
        provider={provider}
        step={step}
        onStep={setStep}
        onManual={() => open('manual')}
      />
    );
  }

  const openHelp = () => {
    if (overlay !== 'help') open('help');
  };
  return (
    <HelpContext value={openHelp}>
      {/* Hide it instead of removing it, to keep the drafts and the votes. */}
      <div hidden={overlay !== undefined || !isConnected}>{current}</div>
      {!isConnected && (
        <Offline
          match={match}
          isElsewhere={link === 'elsewhere'}
          onRetry={game.reconnect}
        />
      )}
      {isConnected && overlay === 'help' && (
        <Help
          match={match}
          hasSeat={hasSeat}
          onManual={() => open('manual')}
          onVideos={() => open('videos')}
          onPrivacy={() => open('privacy')}
          onLeave={leave}
          onClose={close}
        />
      )}
      {isConnected && overlay === 'manual' && <Manual onClose={close} />}
      {isConnected && overlay === 'videos' && <Videos onClose={close} />}
      {isConnected && overlay === 'privacy' && (
        <Privacy provider={provider} onClose={close} />
      )}
      {isConnected && closesAtMs !== null && (
        <ClosingNotice
          closesAt={closesAtMs}
          onStay={() => game.act({type: 'stay'})}
        />
      )}
    </HelpContext>
  );
}
