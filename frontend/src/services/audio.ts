/**
 * @file Play the recorded sounds of the game, and its music without gaps.
 */

import {CUES, TRACKS} from './recordings.ts';
import type {Cue, Track} from './recordings.ts';
import {getSound, subscribeToSound} from './sound.ts';

/** Choose the way out of a sound: the music can be hushed. */
export type Channel = 'effects' | 'music';

/** Hold what another part of the page needs to play through the same volume. */
export interface AudioOutput {
  readonly context: AudioContext;
  /** Connect here: it obeys the volume and the mute button. */
  readonly output: AudioNode;
}

interface Engine extends AudioOutput {
  /** Let the sounds of the game out. */
  readonly effects: GainNode;
  readonly music: GainNode;
  /** Keep each recording that has already arrived. */
  readonly sounds: Map<Cue | Track, AudioBuffer>;
}

/** Remember the music that plays. */
interface Playing {
  readonly track: Track;
  readonly source: AudioBufferSourceNode;
  readonly gain: GainNode;
  /** Count the seconds of the music that went by, at a moment of the audio. */
  place: number;
  measuredAt: number;
}

/** Play the game as loud as it was recorded, at the first volume. */
const GAME_GAIN = 1.35;
/** Hold only the peaks, without changing how the music breathes. */
const GAME_LIMIT = {threshold: -4, knee: 4, ratio: 20};
/** Cut the music here: each file goes on for a while after its end. */
const LOOP_START_S = 1;
/** Repeat the start when the music gets this far from the other phones. */
const MAX_DRIFT_S = 0.5;
/** Correct less than that with a change of speed that nobody notices. */
const SPEED_PER_DRIFT = 0.2;
const MAX_SPEED_CHANGE = 0.02;
const SECOND_MS = 1000;
/** Avoid clicks when a volume changes. */
const FADE_S = 0.05;
const HUSH_S = 0.3;
const MUSIC_FADE_S = 0.5;
/** Move the volume of the music this fast. */
const MUSIC_SLOPE_S = 0.12;

let engine: Engine | null = null;
let playing: Playing | null = null;
let hushes = 0;
const loading = new Set<Cue | Track>();

/**
 * Move a volume without a click.
 * @param node What to change.
 * @param value The new volume.
 * @param seconds How long it takes, more or less.
 */
function setGain(node: GainNode, value: number, seconds: number): void {
  node.gain.setTargetAtTime(value, node.context.currentTime, seconds);
}

/**
 * Compute the volume of everything. Its square sounds even to the ear.
 * @return The volume, from 0 to 1.
 */
function computeVolume(): number {
  const {isOn, volume} = getSound();
  return isOn ? volume * volume : 0;
}

/**
 * Bring the recordings that are missing. The game goes on without the ones that
 * fail, and the next touch asks for them again.
 * @param to Where to keep them.
 */
function loadSounds({context, sounds}: Engine): void {
  const names = [...CUES, ...(Object.keys(TRACKS) as Track[])];
  for (const name of names) {
    if (sounds.has(name) || loading.has(name)) continue;
    loading.add(name);
    void fetch(`/sound/${name}.mp3`)
      .then(async (answer) => {
        if (!answer.ok) return;
        const data = await answer.arrayBuffer();
        sounds.set(name, await context.decodeAudioData(data));
      })
      .catch(() => undefined)
      .finally(() => loading.delete(name));
  }
}

/**
 * Create the way out of every sound and make it follow the settings.
 * @return The way out.
 */
function createEngine(): Engine {
  const context = new AudioContext();
  const output = context.createGain();
  const effects = context.createGain();
  const music = context.createGain();
  output.gain.value = computeVolume();
  effects.gain.value = computeVolume() * GAME_GAIN;
  music.gain.value = hushes > 0 ? 0 : 1;
  const limiter = context.createDynamicsCompressor();
  limiter.threshold.value = GAME_LIMIT.threshold;
  limiter.knee.value = GAME_LIMIT.knee;
  limiter.ratio.value = GAME_LIMIT.ratio;
  music.connect(effects).connect(limiter).connect(context.destination);
  // Level the voice of the videos, which is softer.
  const leveler = context.createDynamicsCompressor();
  output.connect(leveler).connect(context.destination);
  subscribeToSound(() => {
    setGain(output, computeVolume(), FADE_S);
    setGain(effects, computeVolume() * GAME_GAIN, FADE_S);
  });
  document.addEventListener('visibilitychange', () => {
    // Stay silent while the player looks at another page.
    void (document.hidden ? context.suspend() : context.resume());
  });
  return {context, output, effects, music, sounds: new Map()};
}

/**
 * Get ready to sound. Call it while attending a tap or a key, because browsers
 * refuse any sound before.
 * @return The way out for other sounds, such as a voice, or null when this
 *     browser cannot sound.
 */
export function unlockAudio(): AudioOutput | null {
  if (typeof AudioContext === 'undefined') return null;
  engine ??= createEngine();
  if (engine.context.state !== 'running') void engine.context.resume();
  loadSounds(engine);
  return engine;
}

/**
 * Tell whether a sound would be heard now.
 * @return Whether there was a tap before and the page is in sight.
 */
export function isAudioReady(): boolean {
  return engine?.context.state === 'running';
}

/**
 * Silence the music while something more important sounds, such as a voice.
 * @return Function that brings it back.
 */
export function hushMusic(): () => void {
  let isHushing = true;
  hushes += 1;
  if (engine) setGain(engine.music, 0, HUSH_S);
  return () => {
    if (!isHushing) return;
    isHushing = false;
    hushes -= 1;
    if (engine && hushes === 0) setGain(engine.music, 1, HUSH_S);
  };
}

/**
 * Play a short sound. It is lost before the first tap of the player, or while
 * its recording has not arrived.
 * @param cue Which one.
 * @param wait Seconds to wait.
 * @param channel Its way out.
 */
export function playSound(
  cue: Cue,
  wait = 0,
  channel: Channel = 'effects',
): void {
  const buffer = engine?.sounds.get(cue);
  if (!engine || !buffer || !isAudioReady() || !getSound().isOn) return;
  const source = new AudioBufferSourceNode(engine.context, {buffer});
  source.connect(engine[channel]);
  source.start(engine.context.currentTime + Math.max(0, wait));
}

/** Stop the music little by little. */
function stopMusic(): void {
  if (!playing) return;
  const {source, gain} = playing;
  const now = gain.context.currentTime;
  gain.gain.cancelScheduledValues(now);
  gain.gain.setTargetAtTime(0, now, MUSIC_SLOPE_S);
  source.stop(now + MUSIC_FADE_S);
  playing = null;
}

/**
 * Bring the music closer to the place where it should be.
 * @param music What plays.
 * @param place The place, in seconds.
 * @param length Seconds after which the music repeats.
 * @return Whether it is close enough to go on without a jump.
 */
function adjustSpeed(music: Playing, place: number, length: number): boolean {
  const speed = music.source.playbackRate;
  const now = music.gain.context.currentTime;
  music.place += (now - music.measuredAt) * speed.value;
  music.measuredAt = now;
  const ahead = (place - music.place) % length;
  // Take the short way around the loop.
  const drift = ahead - Math.round(ahead / length) * length;
  if (Math.abs(drift) > MAX_DRIFT_S) return false;
  const change = drift * SPEED_PER_DRIFT;
  speed.value =
    1 + Math.max(-MAX_SPEED_CHANGE, Math.min(MAX_SPEED_CHANGE, change));
  return true;
}

/**
 * Keep a piece of music playing at the place where the clock says, so that all
 * the phones of a room are at the same one. Call it often.
 * @param track The music, or null for silence.
 * @param nowMs The time, by the clock of the server.
 */
export function keepMusic(track: Track | null, nowMs: number): void {
  if (!engine || !isAudioReady()) return;
  const {context, music, sounds} = engine;
  const buffer = track && sounds.get(track);
  if (!track || !buffer) {
    stopMusic();
    return;
  }
  const length = TRACKS[track];
  const place = (nowMs / SECOND_MS) % length;
  const now = context.currentTime;
  if (playing?.track === track && adjustSpeed(playing, place, length)) return;
  stopMusic();
  const gain = new GainNode(context, {gain: 0});
  const source = new AudioBufferSourceNode(context, {
    buffer,
    loop: true,
    loopStart: LOOP_START_S,
    loopEnd: LOOP_START_S + length,
  });
  gain.gain.setTargetAtTime(1, now, MUSIC_SLOPE_S);
  source.connect(gain).connect(music);
  // Skip the first second of the file, which the loop never plays.
  const start = (place - LOOP_START_S + length) % length;
  source.start(now, LOOP_START_S + start);
  playing = {track, source, gain, place, measuredAt: now};
}
