/**
 * @file Keep the voice at the same place as the video.
 */

import {useEffect, useEffectEvent} from 'react';

import type {Language} from '../protocol.ts';
import {unlockAudio} from '../services/audio.ts';
import type {Scene} from './videos.ts';
import {loadClip, playClip} from './voice.ts';

const SECOND_MS = 1000;

interface Options {
  /** Name the captions of the video, in order. */
  readonly captions: ReadonlyArray<Scene['caption']>;
  /** Say which one is on the screen. */
  readonly current: number;
  readonly language: Language;
  readonly isSpeaking: boolean;
  readonly jumps: number;
  /** Say how long ago the scene started, in milliseconds. */
  readonly time: number;
}

/**
 * Say the caption of the current scene. After a change of language, it goes on
 * in the other one from the same moment.
 * @param options What to say and when.
 */
export function useVoice({
  captions,
  current,
  language,
  isSpeaking,
  jumps,
  time,
}: Options): void {
  // Ask for the time when the recording arrives, not when it was requested.
  const getTime = useEffectEvent(() => time);
  const getUrls = useEffectEvent(() =>
    captions.map((caption) => `/voice/${language}/${caption}.mp3`),
  );

  useEffect(() => {
    const to = isSpeaking ? unlockAudio() : null;
    if (!to) return undefined;
    let isOver = false;
    let stop: (() => void) | null = null;
    const speak = async () => {
      const urls = getUrls();
      const url = urls[current];
      if (!url) return;
      const clip = await loadClip(to, url);
      if (clip && !isOver) stop = playClip(to, clip, getTime() / SECOND_MS);
      // Prepare the next one, so that it starts with its scene.
      const next = urls[current + 1];
      if (next) void loadClip(to, next);
    };
    void speak();
    return () => {
      isOver = true;
      stop?.();
    };
  }, [current, language, isSpeaking, jumps]);
}
