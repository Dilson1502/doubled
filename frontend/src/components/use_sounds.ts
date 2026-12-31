/**
 * @file Play what happens in the game. During a match, what only one phone
 * would play needs headphones: see services/public_match.ts.
 */

import {useEffect, useRef} from 'react';

import type {LobbyView} from '../protocol.ts';
import {
  hushMusic,
  isAudioReady,
  playNotes,
  unlockAudio,
} from '../services/audio.ts';
import type {Note} from '../services/audio.ts';
import {playCue} from '../services/cues.ts';
import type {GameState, MatchState} from '../services/game.ts';
import {composeFootsteps, composeMusic} from '../services/music.ts';
import {listCues, readPublicMatch} from '../services/public_match.ts';
import type {PublicMatch} from '../services/public_match.ts';
import {getSound} from '../services/sound.ts';

const SECOND_MS = 1000;
const COMPOSE_EVERY_MS = 100;
/** Compose this much ahead, so that a slow phone does not leave gaps. */
const AHEAD_MS = 350;
const TOUCHABLE = 'button, a, input[type="checkbox"], [role="button"]';

/**
 * Tell whether the sounds that only this phone plays must wait.
 * @param match State of the match, or null.
 * @return Whether others could learn something from them.
 */
function isPrivacyNeeded(match: MatchState | null): boolean {
  return match !== null && !match.ending && !getSound().hasHeadphones;
}

/**
 * Answer to each touch, and get ready to sound with the first one.
 * @param match State of the match, or null.
 */
function useTouches(match: MatchState | null): void {
  const latest = useRef(match);
  useEffect(() => {
    latest.current = match;
  }, [match]);
  useEffect(() => {
    const unlock = () => void unlockAudio();
    const answer = (event: MouseEvent) => {
      const audio = unlockAudio();
      const {target} = event;
      if (!audio || !(target instanceof Element)) return;
      if (!target.closest(TOUCHABLE) || isPrivacyNeeded(latest.current)) return;
      // Wait for the first touch to turn the synthesizer on.
      void audio.context.resume().then(() => playCue('tap'));
    };
    // Attend it before the buttons, which may remove themselves.
    document.addEventListener('click', answer, true);
    document.addEventListener('keydown', unlock, true);
    return () => {
      document.removeEventListener('click', answer, true);
      document.removeEventListener('keydown', unlock, true);
    };
  }, []);
}

/**
 * Tell who comes, who goes and who is ready in the waiting room.
 * @param lobby The waiting room, or null.
 */
function useLobbySounds(lobby: LobbyView | null): void {
  const seats = lobby?.seats.length ?? 0;
  const ready = lobby?.seats.filter((seat) => seat.is_ready).length ?? 0;
  const before = useRef({seats, ready});
  useEffect(() => {
    const {current} = before;
    before.current = {seats, ready};
    if (seats === 0 || current.seats === 0) return;
    if (seats > current.seats) playCue('arrive');
    else if (seats < current.seats) playCue('depart');
    else if (ready > current.ready) playCue('ready');
  }, [seats, ready]);
}

/**
 * Play the music, which is calm outside of a match, and what everybody hears of
 * a match.
 * @param match State of the match, or null.
 * @param isElsewhere Whether the player left this page for another one.
 */
function useMatchSounds(match: MatchState | null, isElsewhere: boolean): void {
  const heard = useRef<PublicMatch | null>(null);
  const latest = useRef(match);
  useEffect(() => {
    latest.current = match;
    const known = match && readPublicMatch(match);
    if (known) listCues(heard.current, known).forEach(playCue);
    heard.current = known;
  }, [match]);

  useEffect(() => {
    if (isElsewhere) return undefined;
    let composedUntil = 0;
    const timer = setInterval(() => {
      if (!isAudioReady()) return;
      const {current} = latest;
      const now = Date.now() + (current?.clockOffsetMs ?? 0);
      // Start again when the clock jumps, as it does when a match opens.
      if (composedUntil > now + AHEAD_MS) composedUntil = now;
      const from = Math.max(now, composedUntil);
      const to = now + AHEAD_MS;
      if (from >= to) return;
      composedUntil = to;
      const wait = (from - now) / SECOND_MS;
      const delay = (notes: ReadonlyArray<Note>) =>
        notes.map((note) => ({...note, at: note.at + wait}));
      const known = current && readPublicMatch(current);
      playNotes(delay(composeMusic(known, from, to)), 'music');
      const walk = current?.walks[current.view.own.character];
      if (walk && !isPrivacyNeeded(current)) {
        playNotes(delay(composeFootsteps(walk, from, to)));
      }
    }, COMPOSE_EVERY_MS);
    return () => clearInterval(timer);
  }, [isElsewhere]);
}

/**
 * Tell this player, only with headphones, what happens to their character.
 * @param match State of the match, or null.
 */
function usePrivateSounds(match: MatchState | null): void {
  const chat = match?.view.chat;
  const line = chat?.at(-1);
  const lines = chat?.length ?? 0;
  const isWhisper =
    line !== undefined &&
    line.room !== null &&
    line.character !== match?.view.own.character;
  const rejection = match?.rejection ?? null;
  const before = useRef({lines, rejection});
  const needsPrivacy = isPrivacyNeeded(match);
  useEffect(() => {
    const {current} = before;
    before.current = {lines, rejection};
    if (needsPrivacy) return;
    if (lines > current.lines && isWhisper) playCue('whisper');
    if (rejection && rejection !== current.rejection) playCue('refuse');
  }, [lines, isWhisper, rejection, needsPrivacy]);
}

/**
 * Play everything that the game sounds like.
 * @param state What the screens draw.
 * @param isReading Whether the manual or the videos, which have a voice, are
 *     open.
 */
export function useSounds(
  {link, lobby, match}: GameState,
  isReading: boolean,
): void {
  useTouches(match);
  useLobbySounds(match ? null : lobby);
  // Leave the match to the page that this player opened last.
  const isElsewhere = link === 'elsewhere';
  useMatchSounds(isElsewhere ? null : match, isElsewhere);
  usePrivateSounds(match);
  useEffect(() => (isReading ? hushMusic() : undefined), [isReading]);
}
