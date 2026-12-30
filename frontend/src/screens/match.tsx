/**
 * @file Choose the screen of a match from its phase and from what this player
 * can do.
 */

import {useEffect, useRef, useState} from 'react';
import type {ReactElement} from 'react';

import type {RepairStart} from '../components/repair_button.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Problem, Station} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {playTone} from '../services/sound.ts';
import {Encounter} from './encounter.tsx';
import {Ending} from './ending.tsx';
import {Ghost} from './ghost.tsx';
import {MapScreen} from './map.tsx';
import {Meeting} from './meeting.tsx';
import {Result} from './result.tsx';
import {Role} from './role.tsx';
import {NoVote, Vote} from './vote.tsx';

/**
 * Play a beep when the phase, the state of this player or the chat change.
 * @param match State of the match.
 */
function useSounds(match: MatchState): void {
  const {phase, own, chat} = match.view;
  const line = chat.at(-1);
  const isFromOther = line !== undefined && line.character !== own.character;
  const before = useRef({
    phase,
    standing: own.standing,
    lines: chat.length,
  });
  useEffect(() => {
    const {current} = before;
    if (current.standing !== own.standing) playTone('danger');
    else if (current.phase !== phase) playTone('phase');
    else if (chat.length > current.lines && isFromOther) playTone('message');
    before.current = {phase, standing: own.standing, lines: chat.length};
  }, [phase, own.standing, chat.length, isFromOther]);
}

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly maxLives: number;
  readonly problem: Problem | null;
  readonly startsTalking: boolean;
  readonly onAct: (action: ActionBody) => void;
  readonly onClose: () => void;
}

/**
 * Draw the current screen of the match.
 * @return The screen.
 */
export function Match({
  station,
  match,
  maxLives,
  problem,
  startsTalking,
  onAct,
  onClose,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const {phase, round, own} = match.view;
  const isStart = phase === 'map' && round === 1;
  const [knowsRole, setKnowsRole] = useState(!isStart);
  const [repair, setRepair] = useState<RepairStart | null>(null);
  // Remember the round, so that a new one starts on the map.
  const [talkRound, setTalkRound] = useState(startsTalking ? round : 0);
  useSounds(match);

  const startRepair = (start: RepairStart) => {
    setRepair(start);
    onAct({type: 'repair'});
  };
  const common = {match, maxLives, onAct};

  let screen: ReactElement;
  let news = texts.round(round, match.view.rounds);
  if (match.ending) {
    const {ending} = match;
    screen = (
      <Ending
        match={match}
        ending={ending}
        problem={problem}
        onRematch={onClose}
      />
    );
    news = '';
  } else if (own.standing !== 'playing') {
    screen = <Ghost match={match} onAct={onAct} />;
  } else if (isStart && !knowsRole) {
    screen = <Role match={match} onContinue={() => setKnowsRole(true)} />;
  } else if (phase === 'meeting') {
    screen = <Meeting {...common} />;
    news = texts.meeting;
  } else if (phase === 'vote') {
    screen = own.can_vote ? <Vote {...common} /> : <NoVote {...common} />;
    news = own.can_vote ? texts.oneVoteTitle : texts.noLivesTitle;
  } else if (phase === 'result' || phase === 'reveal') {
    screen = <Result {...common} />;
    news = texts.resultTitle;
  } else if (talkRound === round) {
    screen = (
      <Encounter
        station={station}
        match={match}
        repair={repair}
        onRepair={startRepair}
        onAct={onAct}
        onLeave={() => setTalkRound(0)}
      />
    );
  } else {
    screen = (
      <MapScreen
        {...common}
        station={station}
        repair={repair}
        onRepair={startRepair}
        onTalk={() => setTalkRound(round)}
      />
    );
  }
  return (
    <>
      <p className="only-heard" role="status">
        {news}
      </p>
      {screen}
    </>
  );
}
