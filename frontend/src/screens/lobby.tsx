/**
 * @file Show who is in the room while the others arrive.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {LobbyView, Problem} from '../protocol.ts';
import {
  MIN_PLAYERS,
  SUGGESTED_PLAYERS,
  describeMatch,
} from '../services/match.ts';

const COPIED_MS = 2000;

/**
 * Tell the host what the room is waiting for.
 * @param lobby The waiting room.
 * @param texts Texts of the page.
 * @return The sentence.
 */
function explainWait(lobby: LobbyView, texts: Texts): string {
  const missing = MIN_PLAYERS - lobby.seats.length;
  if (missing > 0) return texts.missingPlayers(missing);
  const writing = lobby.seats.filter((seat) => !seat.is_ready);
  if (writing.length === 1 && writing[0]) {
    return texts.missingInterview(writing[0].name);
  }
  if (writing.length > 1) return texts.missingInterviews(writing.length);
  return texts.allReady;
}

interface Props {
  readonly lobby: LobbyView;
  readonly inviteToken: string | null;
  readonly problem: Problem | null;
  readonly onChange: () => void;
  readonly onStart: () => void;
  readonly onLeave: () => void;
}

/**
 * Draw the waiting room of the host, or of the others.
 * @return The screen.
 */
export function Lobby({
  lobby,
  inviteToken,
  problem,
  onChange,
  onStart,
  onLeave,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const [isCopied, setCopied] = useState(false);
  const isHost = lobby.seats[lobby.own_seat]?.is_host ?? false;
  const host = lobby.seats.find((seat) => seat.is_host)?.name ?? '';
  const players = lobby.seats.length;
  const isIdeal = players >= SUGGESTED_PLAYERS;
  const {enemies} = describeMatch(players, lobby.options.ais);
  let summary = texts.bothEnemies;
  if (enemies.length === 1) {
    summary = enemies[0] === 'ai' ? texts.onlyAi : texts.onlyImpostor;
  }

  const copy = async () => {
    // Put the token after the #, which the browser never sends to a server.
    const url = new URL('/', location.href);
    url.hash = `join=${inviteToken ?? lobby.code}`;
    try {
      await navigator.clipboard.writeText(url.href);
    } catch {
      // Let the player copy the code by hand: the browser refused.
      return;
    }
    setCopied(true);
    setTimeout(() => setCopied(false), COPIED_MS);
  };

  return (
    <Screen isTight>
      <h1 className="title title-18">{texts.lobbyTitle}</h1>
      <div className="box code">
        <strong>{lobby.code}</strong>
        <button type="button" className="chip" onClick={() => void copy()}>
          {isCopied ? texts.linkCopied : texts.copyLink}
        </button>
      </div>
      <ul className="seats">
        {lobby.seats.map((seat, i) => {
          let status = seat.is_ready ? texts.ready : texts.writing;
          if (seat.is_host && seat.is_ready) status = texts.host;
          return (
            <li key={seat.color}>
              <Character color={seat.color} size={56} />
              <span className="seat-name">
                {i === lobby.own_seat ? texts.you : seat.name}
              </span>
              <span className="seat-status">{status}</span>
            </li>
          );
        })}
      </ul>
      {players >= MIN_PLAYERS && (
        <p className={`box ${isIdeal ? 'is-ideal' : ''}`}>
          {isIdeal ? texts.idealGroup(players) : texts.smallGroup(players)}
          <br />
          <span className="soft">{texts.suggestedGroup}</span>
        </p>
      )}
      <div className="box rules">
        <div>
          {summary}
          <br />
          {texts.livesSummary(lobby.options.lives)}
        </div>
        {isHost && (
          <button type="button" className="chip" onClick={onChange}>
            {texts.change}
          </button>
        )}
      </div>
      <p className="hint" role="status">
        {isHost ? explainWait(lobby, texts) : texts.onlyHostChanges}
      </p>
      {problem && (
        <p className="alert" role="alert">
          {texts.problems[problem.code]}
        </p>
      )}
      {isHost ? (
        <Button isDisabled={!lobby.can_start} onPress={onStart}>
          {texts.start}
        </Button>
      ) : (
        <p className="waiting">{texts.hostStarts(host)}</p>
      )}
      <button type="button" className="link link-danger" onClick={onLeave}>
        {texts.leaveRoom}
      </button>
    </Screen>
  );
}
