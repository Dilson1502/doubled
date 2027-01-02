/**
 * @file Talk with whoever is in the same room.
 */

import type {CSSProperties, ReactElement} from 'react';

import {Bar} from '../components/bar.tsx';
import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {ChatForm, ChatLog} from '../components/chat.tsx';
import {Clock} from '../components/clock.tsx';
import {ROOM_COLORS} from '../components/colors.ts';
import {RepairButton} from '../components/repair_button.tsx';
import {
  RepairInvitation,
  RepairProgress,
  useInvitation,
} from '../components/repair_panel.tsx';
import {COUNTDOWN_MS, useNow} from '../components/use_now.ts';
import {useLanguage} from '../i18n/index.ts';
import type {Station} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {
  FIRST_ROUND_WITH_ELIMINATIONS,
  findCharacter,
  findOwn,
  getOwnZone,
  getRepairStep,
  isRepairing,
  listCompanions,
  listLines,
} from '../services/match.ts';

const BIG = 96;
const SMALL = 64;
const TINY = 40;
const FEW = 2;
const SOME = 4;

/**
 * Choose the size of the characters so that all of them fit.
 * @param count Characters in the room.
 * @param isImpostor Whether the panel of the impostor needs the space.
 * @return Width of each one, in pixels.
 */
function chooseSize(count: number, isImpostor: boolean): number {
  if (count > SOME) return TINY;
  return isImpostor || count > FEW ? SMALL : BIG;
}

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly onAct: (action: ActionBody) => void;
  readonly onLeave: () => void;
}

/**
 * Draw the room, the messages and what this player can do.
 * @return The screen.
 */
export function Encounter({
  station,
  match,
  onAct,
  onLeave,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  const {own, round} = match.view;
  const isImpostor = own.role === 'impostor';
  const zone = getOwnZone(match, station, now);
  const people = listCompanions(match, station, now);
  const lines = listLines(match, zone);
  const [first] = people;
  const isAlone = people.length === 1;
  const size = chooseSize(people.length + 1, isImpostor);
  const colors = ROOM_COLORS[zone];
  const {asking, refuse} = useInvitation(match);
  const isBusy = isRepairing(match, own.character);
  const isSafe = first !== undefined && isRepairing(match, first.id);
  const canEliminate =
    own.can_act &&
    !isBusy &&
    !isSafe &&
    isAlone &&
    round >= FIRST_ROUND_WITH_ELIMINATIONS;
  const endsAt = match.view.encounter_ends_at_ms;
  const isOver = endsAt !== null && now + match.clockOffsetMs >= endsAt;
  const isInRoom = zone !== 'hallway';

  let hint = own.can_act ? texts.oneAction : texts.actionUsed;
  if (isBusy || isSafe) hint = texts.noActionInRepair;

  return (
    <main
      className="encounter"
      style={{'--wall': colors.wall, '--floor': colors.floor} as CSSProperties}
    >
      <div className="encounter-top">
        <Bar>
          <Clock match={match} until={endsAt} />
        </Bar>
        <h1 className="title title-18">{texts.zones[zone]}</h1>
        <div className="encounter-people">
          <Character
            color={findOwn(match).color}
            size={size}
            face={isImpostor ? 'impostor' : 'human'}
          />
          {people.map((person) => (
            <Character key={person.id} color={person.color} size={size} />
          ))}
        </div>
      </div>
      <RepairProgress match={match} />
      <ChatLog className="encounter-log" count={lines.length}>
        <p className="encounter-lead">
          {isAlone && first
            ? texts.youAreAloneWith(first.name)
            : people.map(({name}) => name).join(', ') || texts.nobodyHere}
        </p>
        {lines.map((line, i) => {
          const isOwn = line.character === own.character;
          return (
            <p key={i} className={isOwn ? 'bubble bubble-own' : 'bubble'}>
              {!isOwn && !isAlone && (
                <strong>{findCharacter(match, line.character).name}: </strong>
              )}
              {line.text}
            </p>
          );
        })}
      </ChatLog>
      {isOver && (
        <p className="hint encounter-alert" role="status">
          {texts.encounterOver}
        </p>
      )}
      <ChatForm
        isClosed={isOver}
        rejection={match.rejection}
        placeholder={texts.type}
        onSend={(text) => onAct({type: 'talk', text})}
      />
      {match.rejection && (
        <p className="alert encounter-alert" role="alert">
          {texts.rejections[match.rejection.code]}
        </p>
      )}
      {isImpostor && (
        <div className="secret">
          <div className="stack-6">
            <h2>{texts.youAreImpostor}</h2>
            <p>{texts.impostorTip}</p>
          </div>
          <div className="pair">
            <Button
              tone="outline"
              isSmall
              isDisabled={!own.can_act || !isInRoom || isBusy}
              onPress={() => onAct({type: 'sabotage'})}
            >
              {texts.sabotage}
            </Button>
            <Button
              tone="danger"
              isSmall
              isDisabled={!canEliminate}
              onPress={() => {
                if (first) onAct({type: 'eliminate', target: first.id});
              }}
            >
              {texts.eliminate}
            </Button>
          </div>
          <p className="hint">{hint}</p>
        </div>
      )}
      {getRepairStep(match) === 'wait' && (
        <p className="hint encounter-alert" role="status">
          {texts.waitHere}
        </p>
      )}
      {asking !== null && (
        <RepairInvitation
          name={findCharacter(match, asking).name}
          onHelp={() => onAct({type: 'repair'})}
          onRefuse={refuse}
        />
      )}
      <div className="pair encounter-actions">
        {asking === null && (
          <RepairButton station={station} match={match} onAct={onAct} />
        )}
        <Button isSmall isWide={!isInRoom || asking !== null} onPress={onLeave}>
          {texts.leave}
        </Button>
      </div>
    </main>
  );
}
