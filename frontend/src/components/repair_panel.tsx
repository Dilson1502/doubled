/**
 * @file Ask this player for help to repair, and show how the repair goes.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {
  REPAIR_ALONE_MS,
  REPAIR_MS,
  findCharacter,
  getRepairStep,
} from '../services/match.ts';
import {Button} from './button.tsx';
import {useRepairLeft} from './repair_button.tsx';

const SECOND_MS = 1000;

/**
 * Draw the progress of the repair of this player.
 * @return The progress, or null when they do not repair.
 */
export function RepairProgress({
  match,
}: {
  readonly match: MatchState;
}): ReactElement | null {
  const {texts} = useLanguage();
  const left = useRepairLeft(match);
  const {room_repair: repair, own} = match.view;
  if (!repair || getRepairStep(match) !== 'repair') return null;
  const partner = repair.characters.find((id) => id !== own.character);
  const total = (partner ? REPAIR_MS : REPAIR_ALONE_MS) / SECOND_MS;
  const done = Math.max(0, total - left);
  return (
    <section className="repair-progress">
      <h2 role="status">
        {partner
          ? texts.repairingWith(findCharacter(match, partner).name)
          : texts.repairingAlone}
      </h2>
      <div
        className="repair-steps"
        role="progressbar"
        aria-label={texts.repairs}
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={done}
      >
        {Array.from({length: total}, (_, i) => (
          <i key={i} className={i < done ? 'is-done' : ''} />
        ))}
      </div>
      <p className="hint">{partner ? texts.stayStill : texts.stayStillAlone}</p>
    </section>
  );
}

interface InvitationProps {
  readonly match: MatchState;
  readonly onAct: (action: ActionBody) => void;
}

/**
 * Draw who asks this player for help. Whoever asks is not told about a no.
 * @return The question, or null when nobody asks or the answer was no.
 */
export function RepairInvitation({
  match,
  onAct,
}: InvitationProps): ReactElement | null {
  const {texts} = useLanguage();
  const [refused, setRefused] = useState<string | null>(null);
  const {room_repair: repair, repairs, repairs_goal: goal} = match.view;
  const [asking] = repair?.characters ?? [];
  // Listen again to somebody who stops asking and then asks another time.
  if (refused !== null && refused !== asking) setRefused(null);
  const isOpen = getRepairStep(match) === 'help' && repairs < goal;
  if (!isOpen || !asking || refused === asking) return null;
  return (
    <section className="invitation" role="alert">
      <h2>{texts.asksForHelp(findCharacter(match, asking).name)}</h2>
      <p>{texts.takesTwo}</p>
      <div className="pair">
        <Button tone="repair" isSmall onPress={() => onAct({type: 'repair'})}>
          {texts.help}
        </Button>
        <Button tone="second" isSmall onPress={() => setRefused(asking)}>
          {texts.notNow}
        </Button>
      </div>
    </section>
  );
}
