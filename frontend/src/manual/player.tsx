/**
 * @file Draw the videos and their controls. They are drawn by the page instead
 * of being files, so that the language can change in the middle of one.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import {SceneDrawing} from './scene.tsx';
import {SCENE_MS, SETTLED_MS} from './timeline.ts';
import {usePlayback} from './use_playback.ts';
import {useVoice} from './use_voice.ts';
import {VIDEOS} from './videos.ts';
import type {Video} from './videos.ts';
import {isVoiceOn, openOutput, setVoiceOn} from './voice.ts';

const SPEAKER = 'M0 3h2v-1h1v-1h1v-1h1v9h-1v-1h-1v-1h-1v-1h-2z';
const WAVES = 'M6 3h1v3h-1zM8 2h1v5h-1z';
const CROSS = 'M6 3h1v1h-1zM8 3h1v1h-1zM7 4h1v1h-1zM6 5h1v1h-1zM8 5h1v1h-1z';

/**
 * Tell whether this person asked their device for less movement.
 * @return Whether they did.
 */
function isMotionReduced(): boolean {
  // Expect no answer where the browser is simulated, as in the tests.
  return (
    'matchMedia' in window &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}

/**
 * Draw one video with its controls.
 * @return The video.
 */
function Player({video}: {readonly video: Video}): ReactElement {
  const {language, texts} = useLanguage();
  const [isStill] = useState(isMotionReduced);
  const [hasVoice, setHasVoice] = useState(isVoiceOn);
  const {scenes} = video;
  const {position, isPlaying, isWaiting, jumps, toggle, moveTo} = usePlayback(
    scenes.length * SCENE_MS,
  );
  const current = Math.min(Math.floor(position / SCENE_MS), scenes.length - 1);
  const scene = scenes[current];
  const time = isStill || isWaiting ? SETTLED_MS : position % SCENE_MS;
  const isOver = position >= scenes.length * SCENE_MS;
  useVoice({
    captions: scenes.map(({caption}) => caption),
    current,
    language,
    isSpeaking: isPlaying && hasVoice,
    jumps,
    time: position % SCENE_MS,
  });

  const play = () => {
    // Open it here: the phones only allow sound after a touch.
    if (hasVoice) openOutput();
    toggle();
  };
  const toggleVoice = () => {
    if (!hasVoice) openOutput();
    setVoiceOn(!hasVoice);
    setHasVoice(!hasVoice);
  };
  return (
    <>
      {scene && (
        <>
          <SceneDrawing
            scene={scene}
            time={isOver && !isStill ? SCENE_MS : time}
          />
          {/* Let the voice speak alone when there is one. */}
          <p
            className="only-heard"
            role="status"
            aria-live={isPlaying && hasVoice ? 'off' : 'polite'}
          >
            {texts.videoCaptions[scene.caption]}
          </p>
        </>
      )}
      <div className="scene-marks">
        {scenes.map(({caption}, i) => (
          <button
            key={caption}
            type="button"
            className={i <= current ? 'is-seen' : ''}
            aria-label={texts.sceneOf(i + 1, scenes.length)}
            aria-current={i === current}
            onClick={() => moveTo(i * SCENE_MS)}
          />
        ))}
      </div>
      <div className="video-controls">
        <Button isSmall onPress={play}>
          {isPlaying ? texts.pause : texts.play}
        </Button>
        <button
          type="button"
          aria-label={texts.voice}
          aria-pressed={hasVoice}
          onClick={toggleVoice}
        >
          <svg
            width="30"
            height="30"
            viewBox="0 0 9 9"
            shapeRendering="crispEdges"
            aria-hidden="true"
          >
            <path d={SPEAKER + (hasVoice ? WAVES : CROSS)} />
          </svg>
        </button>
      </div>
    </>
  );
}

interface PickerProps {
  readonly chosen?: Video['id'];
  readonly onChoose: (id: Video['id']) => void;
}

/**
 * Draw the list of the videos.
 * @return The buttons.
 */
export function VideoPicker({chosen, onChoose}: PickerProps): ReactElement {
  const {texts} = useLanguage();
  return (
    <div className="video-picker">
      {VIDEOS.map(({id}) => (
        <button
          key={id}
          type="button"
          aria-pressed={chosen && id === chosen}
          onClick={() => onChoose(id)}
        >
          {texts.videoTitles[id]}
        </button>
      ))}
    </div>
  );
}

interface Props {
  readonly first: Video['id'];
  readonly backLabel: string;
  readonly onBack: () => void;
}

/**
 * Draw the screen of the videos.
 * @return The screen.
 */
export function VideoScreen({first, backLabel, onBack}: Props): ReactElement {
  const {texts} = useLanguage();
  const [chosen, setChosen] = useState(first);
  const video = VIDEOS.find(({id}) => id === chosen);
  return (
    <Screen
      isTight
      left={
        <button type="button" className="manual-back" onClick={onBack}>
          {backLabel}
        </button>
      }
    >
      <h1 className="only-heard">{texts.videos}</h1>
      <VideoPicker chosen={chosen} onChoose={setChosen} />
      {/* Start again from the first scene with each video. */}
      {video && <Player key={chosen} video={video} />}
    </Screen>
  );
}
