/**
 * @file Play short beeps, like the ones of an old console, without any file.
 */

const STORAGE_KEY = 'sound';
const VOLUME = 0.04;
const SECONDS = 0.12;
const TONES = {message: 520, phase: 300, danger: 140};

/** Name each beep. */
export type Tone = keyof typeof TONES;

let context: AudioContext | null = null;

/**
 * Tell whether the player wants sound.
 * @return Whether they do. It is true until they turn it off.
 */
export function isSoundOn(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== 'off';
  } catch {
    return true;
  }
}

/**
 * Keep whether the player wants sound.
 * @param isOn Whether they do.
 */
export function setSound(isOn: boolean): void {
  try {
    localStorage.setItem(STORAGE_KEY, isOn ? 'on' : 'off');
  } catch {
    // Ignore it: the browser may block the storage.
  }
}

/**
 * Play a beep if the player wants sound and the browser allows it.
 * @param tone Which one.
 */
export function playTone(tone: Tone): void {
  if (!isSoundOn() || typeof AudioContext === 'undefined') return;
  context ??= new AudioContext();
  // Skip it before the first tap: the browsers keep the sound suspended.
  if (context.state !== 'running') {
    void context.resume();
    return;
  }
  const oscillator = context.createOscillator();
  const gain = context.createGain();
  oscillator.type = 'square';
  oscillator.frequency.value = TONES[tone];
  gain.gain.value = VOLUME;
  oscillator.connect(gain).connect(context.destination);
  oscillator.start();
  oscillator.stop(context.currentTime + SECONDS);
}
