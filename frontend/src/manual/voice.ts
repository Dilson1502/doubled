/**
 * @file Play the recorded voice of the videos. Everything about whether it may
 * sound, and where, is in the first three functions.
 */

const STORAGE_KEY = 'voice';

/** Hold what plays the sound, and where it goes. */
export interface Output {
  readonly context: AudioContext;
  readonly output: AudioNode;
}

let context: AudioContext | null = null;
const clips = new Map<string, Promise<AudioBuffer | null>>();

/**
 * Tell whether this person wants to hear the voice.
 * @return Whether they do. It is true until they turn it off.
 */
export function isVoiceOn(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== 'off';
  } catch {
    return true;
  }
}

/**
 * Keep whether this person wants to hear the voice.
 * @param isOn Whether they do.
 */
export function setVoiceOn(isOn: boolean): void {
  try {
    localStorage.setItem(STORAGE_KEY, isOn ? 'on' : 'off');
  } catch {
    // Ignore it: the browser may block the storage.
  }
}

/**
 * Open the sound. Call it first during a touch, or the phones refuse it.
 * @return Where to play, or null if the browser has no sound.
 */
export function openOutput(): Output | null {
  if (typeof AudioContext === 'undefined') return null;
  context ??= new AudioContext();
  if (context.state !== 'running') void context.resume();
  return {context, output: context.destination};
}

/**
 * Download a recording and prepare it.
 * @param to Where it will play.
 * @param url Its address.
 * @return The recording, or null if it did not arrive.
 */
async function fetchClip(to: Output, url: string): Promise<AudioBuffer | null> {
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Status ${response.status}`);
    return await to.context.decodeAudioData(await response.arrayBuffer());
  } catch {
    // Go on with the captions, and try again the next time.
    clips.delete(url);
    return null;
  }
}

/**
 * Get a recording, which is downloaded only once.
 * @param to Where it will play.
 * @param url Its address.
 * @return The recording, or null if it did not arrive.
 */
export function loadClip(to: Output, url: string): Promise<AudioBuffer | null> {
  const clip = clips.get(url) ?? fetchClip(to, url);
  clips.set(url, clip);
  return clip;
}

/**
 * Play a recording from a moment on.
 * @param to Where to play it.
 * @param clip The recording.
 * @param from Seconds to skip.
 * @return Function that stops it.
 */
export function playClip(
  to: Output,
  clip: AudioBuffer,
  from: number,
): () => void {
  if (from >= clip.duration) return () => undefined;
  const source = to.context.createBufferSource();
  source.buffer = clip;
  source.connect(to.output);
  source.start(0, from);
  return () => source.stop();
}
