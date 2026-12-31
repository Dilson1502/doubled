/**
 * @file Draw the videos and their controls. They are drawn by the page instead
 * of being files, so that the language can change in the middle of one.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import {useSound} from '../services/sound.ts';
import {SceneDrawing} from './scene.tsx';
import {SCENE_MS, SETTLED_MS} from './timeline.ts';
import {usePlayback} from './use_playback.ts';
import {useVoice} from './use_voice.ts';
import {VIDEOS} from './videos.ts';
import type {Video} from './videos.ts';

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
  const {isOn, volume} = useSound();
  const hasVoice = isOn && volume > 0;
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
      <Button isSmall onPress={toggle}>
        {isPlaying ? texts.pause : texts.play}
      </Button>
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
