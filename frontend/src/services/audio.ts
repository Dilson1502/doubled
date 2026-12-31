/**
 * @file Turn notes into sound with the synthesizer of the browser. There are no
 * recordings: every sound of the game is computed here.
 */

import {getSound, subscribeToSound} from './sound.ts';

/** Describe one note. */
export interface Note {
  /** Wait this long, in seconds. */
  readonly at: number;
  /** Count the semitones from the A of 440 Hz. */
  readonly tone: number;
  readonly seconds: number;
  /** Go from 0 to 1. */
  readonly gain: number;
  readonly wave: OscillatorType;
  /** Slide to this tone. */
  readonly slideTo?: number;
  /** Take this long to reach the whole volume, in seconds. */
  readonly attack?: number;
}

/** Choose the way out of a sound: the music can be hushed. */
export type Channel = 'effects' | 'music';

/** Hold what another part of the page needs to play through the same volume. */
export interface AudioOutput {
  readonly context: AudioContext;
  /** Connect here: it obeys the volume and the mute button. */
  readonly output: AudioNode;
}

interface Engine extends AudioOutput {
  readonly output: GainNode;
  readonly music: GainNode;
}

const REFERENCE_HZ = 440;
const OCTAVE = 12;
const ATTACK_S = 0.005;
/** Avoid clicks when a volume changes. */
const FADE_S = 0.05;
const HUSH_S = 0.3;
const SILENCE = 0.0001;

let engine: Engine | null = null;
let hushes = 0;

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
 * Create the synthesizer and make it follow the settings.
 * @return The synthesizer.
 */
function createEngine(): Engine {
  const context = new AudioContext();
  const output = context.createGain();
  const music = context.createGain();
  // Keep the sum of many notes from distorting.
  const limiter = context.createDynamicsCompressor();
  output.gain.value = computeVolume();
  music.gain.value = hushes > 0 ? 0 : 1;
  music.connect(output);
  output.connect(limiter).connect(context.destination);
  subscribeToSound(() => setGain(output, computeVolume(), FADE_S));
  document.addEventListener('visibilitychange', () => {
    // Stay silent while the player looks at another page.
    void (document.hidden ? context.suspend() : context.resume());
  });
  return {context, output, music};
}

/**
 * Get ready to sound. Call it while attending a tap or a key, because browsers
 * refuse any sound before.
 * @return The way out for other sounds, such as a voice, or null when this
 *     browser has no synthesizer.
 */
export function unlockAudio(): AudioOutput | null {
  if (typeof AudioContext === 'undefined') return null;
  engine ??= createEngine();
  if (engine.context.state !== 'running') void engine.context.resume();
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
 * Compute the frequency of a tone.
 * @param tone Semitones from the A of 440 Hz.
 * @return The frequency, in hertz.
 */
function computeFrequency(tone: number): number {
  return REFERENCE_HZ * 2 ** (tone / OCTAVE);
}

/**
 * Play some notes. They are lost before the first tap of the player.
 * @param notes The notes.
 * @param channel Their way out.
 */
export function playNotes(
  notes: ReadonlyArray<Note>,
  channel: Channel = 'effects',
): void {
  if (!engine || !isAudioReady() || !getSound().isOn) return;
  const {context, output, music} = engine;
  for (const note of notes) {
    const start = context.currentTime + Math.max(0, note.at);
    const end = start + note.seconds;
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.type = note.wave;
    oscillator.frequency.setValueAtTime(computeFrequency(note.tone), start);
    if (note.slideTo !== undefined) {
      const target = computeFrequency(note.slideTo);
      oscillator.frequency.exponentialRampToValueAtTime(target, end);
    }
    gain.gain.setValueAtTime(SILENCE, start);
    const peak = start + (note.attack ?? ATTACK_S);
    gain.gain.linearRampToValueAtTime(note.gain, peak);
    gain.gain.exponentialRampToValueAtTime(SILENCE, end);
    oscillator.connect(gain).connect(channel === 'music' ? music : output);
    oscillator.start(start);
    oscillator.stop(end);
  }
}
