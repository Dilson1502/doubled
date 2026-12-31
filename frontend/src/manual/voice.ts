/**
 * @file Play the recorded voice of the videos. The sound of the whole page
 * decides whether it is heard, and how loud.
 */

import type {AudioOutput} from '../services/audio.ts';

const clips = new Map<string, Promise<AudioBuffer | null>>();

/**
 * Download a recording and prepare it.
 * @param to Where it will play.
 * @param url Its address.
 * @return The recording, or null if it did not arrive.
 */
async function fetchClip(
  to: AudioOutput,
  url: string,
): Promise<AudioBuffer | null> {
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
export function loadClip(
  to: AudioOutput,
  url: string,
): Promise<AudioBuffer | null> {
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
  to: AudioOutput,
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
