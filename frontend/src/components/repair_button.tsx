/**
 * @file Repair the room, which takes a few seconds without moving.
 */

import type {ReactElement} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {Station, Tile} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {REPAIR_MS, locateCharacter} from '../services/match.ts';
import {getZone, isSameTile} from '../services/station_map.ts';
import {Button} from './button.tsx';
import {COUNTDOWN_MS, useNow} from './use_now.ts';

const SECOND_MS = 1000;

/** Hold when and where this player started a repair. */
export interface RepairStart {
  readonly at: number;
  readonly tile: Tile;
}

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly started: RepairStart | null;
  readonly onRepair: (start: RepairStart) => void;
}

/**
 * Draw the button of the current room. The hallway has nothing to repair.
 * @return The button, or null in the hallway.
 */
export function RepairButton({
  station,
  match,
  started,
  onRepair,
}: Props): ReactElement | null {
  const {texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  const tile = locateCharacter(match, match.view.own.character, now);
  const room = tile && getZone(station, tile);
  if (!room || room === 'hallway') return null;
  if (match.view.repaired_rooms.includes(room)) {
    return (
      <Button tone="repair" isSmall isDisabled>
        {texts.repaired}
      </Button>
    );
  }
  const left = started ? started.at + REPAIR_MS - now : 0;
  const isRepairing =
    started !== null &&
    left > 0 &&
    isSameTile(started.tile, tile) &&
    match.rejection === null;
  return (
    <Button
      tone="repair"
      isSmall
      isDisabled={isRepairing}
      onPress={() => onRepair({at: Date.now(), tile})}
    >
      {isRepairing
        ? texts.repairing(Math.ceil(left / SECOND_MS))
        : texts.repair}
    </Button>
  );
}
