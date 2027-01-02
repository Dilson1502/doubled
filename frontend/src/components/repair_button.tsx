/**
 * @file Repair the room, which needs two people and a few seconds without
 * moving.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {Station} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {getOwnZone, getRepairStep} from '../services/match.ts';
import {Button} from './button.tsx';
import {COUNTDOWN_MS, useNow} from './use_now.ts';

const SECOND_MS = 1000;

/**
 * Use the time left of the repair of this room.
 * @param match State of the match.
 * @return Seconds, rounded up. It is 0 when nobody repairs.
 */
export function useRepairLeft({view, clockOffsetMs}: MatchState): number {
  const now = useNow(COUNTDOWN_MS) + clockOffsetMs;
  const endsAt = view.room_repair?.ends_at_ms ?? now;
  return Math.max(0, Math.ceil((endsAt - now) / SECOND_MS));
}

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw the button of the current room. The hallway has nothing to repair.
 * @return The button, or null in the hallway.
 */
export function RepairButton({
  station,
  match,
  onAct,
}: Props): ReactElement | null {
  const {texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  const left = useRepairLeft(match);
  const room = getOwnZone(match, station, now);
  if (room === 'hallway') return null;
  const {view} = match;
  const isDone =
    view.repaired_rooms.includes(room) || view.repairs >= view.repairs_goal;
  const step = getRepairStep(match);
  const labels = {
    ask: texts.repair,
    wait: texts.waitingForHelp,
    help: texts.help,
    repair: texts.repairing(left),
    busy: texts.othersRepair,
  };
  return (
    <Button
      tone="repair"
      isSmall
      isDisabled={isDone || (step !== 'ask' && step !== 'help')}
      onPress={() => onAct({type: 'repair'})}
    >
      {isDone ? texts.repaired : labels[step]}
    </Button>
  );
}
