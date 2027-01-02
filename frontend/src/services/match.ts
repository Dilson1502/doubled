/**
 * @file Answer the questions of the screens about the state of a match.
 */

import type {
  ChatLine,
  EnemyRole,
  LobbyView,
  PublicCharacter,
  Station,
  Tile,
  Zone,
} from '../protocol.ts';
import type {MatchState} from './game.ts';
import {getZone} from './station_map.ts';

/** Hold how a character looks and what to call it. */
export interface Person {
  readonly id: string;
  readonly name: string;
  readonly color: PublicCharacter['color'];
}

// Copy the limits of backend/src/config/rules.py. The server checks them too.
export const MIN_PLAYERS = 4;
export const MAX_NAME_CHARS = 12;
export const MAX_CHAT_CHARS = 200;
export const MAX_ANSWER_CHARS = 300;
export const REPAIR_MS = 5000;
export const REPAIR_ALONE_MS = 10_000;
export const MAX_PLAYERS_TO_REPAIR_ALONE = 4;
export const SUGGESTED_PLAYERS = 6;
export const FIRST_ROUND_WITH_ELIMINATIONS = 2;
export const MAX_LIVES = 3;

const SECOND_MS = 1000;
const MINUTE_S = 60;
const SHORT_MATCH = 3;
const LONG_MATCH = 5;

/**
 * Write how much time is left, as minutes and seconds.
 * @param leftMs Time in milliseconds.
 * @return The time, never below zero.
 */
export function formatTime(leftMs: number): string {
  const seconds = Math.max(0, Math.ceil(leftMs / SECOND_MS));
  const rest = String(seconds % MINUTE_S).padStart(2, '0');
  return `${Math.floor(seconds / MINUTE_S)}:${rest}`;
}

/**
 * Tell the enemies and the rounds that a room will have.
 * @param players Players in the room. With too few, assume the usual match.
 * @param ais AIs that the host chose.
 * @return The enemies and the rounds.
 */
export function describeMatch(
  players: number,
  ais: number,
): {enemies: ReadonlyArray<EnemyRole>; rounds: number} {
  if (ais === 0) return {enemies: ['impostor'], rounds: SHORT_MATCH};
  if (players === MIN_PLAYERS) return {enemies: ['ai'], rounds: SHORT_MATCH};
  return {enemies: ['impostor', 'ai'], rounds: LONG_MATCH};
}

/**
 * Tell whether this player has to answer the interview.
 * @param lobby The waiting room.
 * @return Whether the player has to.
 */
export function isInterviewPending(lobby: LobbyView): boolean {
  return lobby.options.ais > 0 && !lobby.seats[lobby.own_seat]?.is_ready;
}

/**
 * Find a character by its identifier.
 * @param match State of the match.
 * @param id The identifier.
 * @return The character.
 */
export function findCharacter(match: MatchState, id: string): Person {
  const found = match.view.characters.find((other) => other.id === id);
  return found ?? {id, name: '?', color: 'white'};
}

/**
 * Find the character of this player.
 * @param match State of the match.
 * @return The character.
 */
export function findOwn(match: MatchState): Person {
  return findCharacter(match, match.view.own.character);
}

/**
 * List the characters that are still in play.
 * @param match State of the match.
 * @return The characters, in the order of the server.
 */
export function listInPlay(match: MatchState): PublicCharacter[] {
  return match.view.characters.filter(({status}) => status === 'in_play');
}

/**
 * List everybody but this player, also who is out of the match.
 * @param match State of the match.
 * @return The characters, in the order of the server.
 */
export function listOthers(match: MatchState): PublicCharacter[] {
  const own = match.view.own.character;
  return match.view.characters.filter(({id}) => id !== own);
}

/** Say what this player can do about the repair of their room. */
export type RepairStep = 'ask' | 'wait' | 'help' | 'repair' | 'busy';

/**
 * Tell what this player can do about the repair of their room.
 * @param match State of the match.
 * @return What to do: ask for help, or repair alone when few players are left;
 *     wait for help; help somebody; go on with a repair; or nothing, because
 *     two others repair it.
 */
export function getRepairStep({view}: MatchState): RepairStep {
  const repair = view.room_repair;
  if (!repair) return 'ask';
  const isIn = repair.characters.includes(view.own.character);
  if (repair.ends_at_ms === null) return isIn ? 'wait' : 'help';
  if (isIn) return 'repair';
  return repair.characters.length > 1 ? 'busy' : 'help';
}

/**
 * Tell whether somebody repairs, so that the impostor cannot act.
 * @param match State of the match.
 * @param id Identifier of the character.
 * @return Whether it repairs now.
 */
export function isRepairing({view}: MatchState, id: string): boolean {
  const repair = view.room_repair;
  return Boolean(repair?.ends_at_ms && repair.characters.includes(id));
}

/**
 * Tell where a character is while it walks.
 * @param match State of the match.
 * @param id Identifier of the character.
 * @param now Time of the browser, in milliseconds.
 * @return Its tile, or null when it is out of sight.
 */
export function locateCharacter(
  match: MatchState,
  id: string,
  now: number,
): Tile | null {
  const walk = match.walks[id];
  if (walk) {
    const elapsed = now + match.clockOffsetMs - walk.started_at_ms;
    const step = Math.max(0, Math.floor(elapsed / walk.step_ms));
    const tile = walk.path[Math.min(step, walk.path.length - 1)];
    if (tile) return tile;
  }
  const place = match.view.positions.find(({character}) => character === id);
  return place?.tile ?? null;
}

/**
 * Tell in which zone this player is.
 * @param match State of the match.
 * @param station The station.
 * @param now Time of the browser, in milliseconds.
 * @return The zone.
 */
export function getOwnZone(
  match: MatchState,
  station: Station,
  now: number,
): Zone {
  const tile = locateCharacter(match, match.view.own.character, now);
  return tile ? getZone(station, tile) : 'hallway';
}

/**
 * List who else is in the zone of this player.
 * @param match State of the match.
 * @param station The station.
 * @param now Time of the browser, in milliseconds.
 * @return The other characters.
 */
export function listCompanions(
  match: MatchState,
  station: Station,
  now: number,
): Person[] {
  const zone = getOwnZone(match, station, now);
  return listInPlay(match).filter(({id}) => {
    if (id === match.view.own.character) return false;
    const tile = locateCharacter(match, id, now);
    return tile !== null && getZone(station, tile) === zone;
  });
}

/**
 * List what was said during this phase in a room, or in the meeting.
 * @param match State of the match.
 * @param room The room, or null for the meeting.
 * @return The lines, in order.
 */
export function listLines(match: MatchState, room: Zone | null): ChatLine[] {
  return match.view.chat
    .slice(match.oldLines)
    .filter((line) => line.room === room);
}
