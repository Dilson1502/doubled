/**
 * @file Choose the screen of a match from its phase and from what this player
 * can do.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {Problem, Station} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {Encounter} from './encounter.tsx';
import {Ending} from './ending.tsx';
import {Ghost} from './ghost.tsx';
import {MapScreen} from './map.tsx';
import {Meeting} from './meeting.tsx';
import {Result} from './result.tsx';
import {Role} from './role.tsx';
import {GhostTopic, Topic} from './topic.tsx';
import {NoVote, Vote} from './vote.tsx';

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
  // Remember the round, so that a new one starts on the map.
  const [talkRound, setTalkRound] = useState(startsTalking ? round : 0);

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
  } else if (phase === 'topic' && own.standing !== 'playing') {
    screen = <GhostTopic match={match} />;
    news = texts.topicTitle;
  } else if (own.standing !== 'playing') {
    screen = <Ghost match={match} onAct={onAct} />;
  } else if (isStart && !knowsRole) {
    screen = <Role match={match} onContinue={() => setKnowsRole(true)} />;
  } else if (phase === 'topic') {
    screen = <Topic {...common} />;
    news = texts.topicTitle;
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
        onAct={onAct}
        onLeave={() => setTalkRound(0)}
      />
    );
  } else {
    screen = (
      <MapScreen
        {...common}
        station={station}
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
