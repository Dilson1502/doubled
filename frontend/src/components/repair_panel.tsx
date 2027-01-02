/**
 * @file Ask this player for help to repair, and show how the repair goes.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {MatchState} from '../services/game.ts';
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

/** Say who asks this player for help, if somebody does. */
interface Invitation {
  /** Identifier of who asks, or null when nobody does or the answer was no. */
  readonly asking: string | null;
  /** Say no. Whoever asks is not told. */
  readonly refuse: () => void;
}

/**
 * Use the question of whoever wants to repair with this player.
 * @param match State of the match.
 * @return Who asks, and how to say no.
 */
export function useInvitation(match: MatchState): Invitation {
  const [refused, setRefused] = useState<string | null>(null);
  const {room_repair: repair, repairs, repairs_goal: goal} = match.view;
  const first = repair?.characters[0] ?? null;
  // Listen again to somebody who stops asking and then asks another time.
  if (refused !== null && refused !== first) setRefused(null);
  const isOpen = getRepairStep(match) === 'help' && repairs < goal;
  return {
    asking: isOpen && refused !== first ? first : null,
    refuse: () => setRefused(first),
  };
}

interface Props {
  /** Name of who asks. */
  readonly name: string;
  readonly onHelp: () => void;
  readonly onRefuse: () => void;
}

/**
 * Draw the question of somebody who wants to repair with this player.
 * @return The question.
 */
export function RepairInvitation({
  name,
  onHelp,
  onRefuse,
}: Props): ReactElement {
  const {texts} = useLanguage();
  return (
    <section className="invitation" role="alert">
      <h2>{texts.asksForHelp(name)}</h2>
      <p>{texts.takesTwo}</p>
      <div className="pair">
        <Button tone="repair" isSmall onPress={onHelp}>
          {texts.help}
        </Button>
        <Button tone="second" isSmall onPress={onRefuse}>
          {texts.notNow}
        </Button>
      </div>
    </section>
  );
}
