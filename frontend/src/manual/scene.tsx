/**
 * @file Draw one moment of a scene.
 */

import type {CSSProperties, ReactElement} from 'react';

import {Character} from '../components/character.tsx';
import {Lives} from '../components/lives.tsx';
import {Logo} from '../components/logo.tsx';
import {getTexts, useLanguage} from '../i18n/index.ts';
import {
  countLetters,
  getNumber,
  getStep,
  isChanged,
  measureLift,
} from './timeline.ts';
import type {Actor, Answers, Bubble, Note, Scene, Steps} from './videos.ts';

const FLOOR_Y = 330;
const HEIGHT_RATIO = 1.25;
const ROOM_CODE = 'K7QX';
const CODE_LETTER_MS = 400;
const VOTE_FALL = 140;
const VOTE_FALL_MS = 300;
const ARROW = 'M3 0h1v1h1v1h1v1h1v1h-1v1h-1v1h-1v1h-1v-3h-3v-1h3z';
const ANSWER_SIZE = 40;

/**
 * Convert a distance of the design into one of the screen, where the scene may
 * be smaller.
 * @param distance The distance.
 * @return The length, in the syntax of CSS.
 */
function convertLength(distance: number): string {
  return `calc(var(--unit) * ${Math.round(distance)})`;
}

/**
 * Move something without changing the place of the rest.
 * @param x Distance to the right.
 * @param y Distance down.
 * @return The style.
 */
function move(x: number, y: number): CSSProperties {
  return {transform: `translate(${convertLength(x)}, ${convertLength(y)})`};
}

/**
 * Draw a character at a moment.
 * @return The drawing.
 */
function ActorDrawing({
  actor,
  time,
}: {
  readonly actor: Actor;
  readonly time: number;
}): ReactElement {
  const {color, size, x, opacity = 1, face = 'human', turns, hopAt} = actor;
  const top = FLOOR_Y - size * HEIGHT_RATIO - measureLift(x, hopAt, time);
  return (
    <div
      className="scene-actor"
      style={{
        ...move(getNumber(x, time), top),
        width: convertLength(size),
        opacity: getNumber(opacity, time),
      }}
    >
      <Character
        color={color}
        size={size}
        face={turns && isChanged(turns.at, time) ? turns.face : face}
      />
    </div>
  );
}

/**
 * Draw a message at a moment.
 * @return The message, or nothing before its first letter.
 */
function BubbleDrawing({
  bubble,
  time,
}: {
  readonly bubble: Bubble;
  readonly time: number;
}): ReactElement | null {
  const {texts} = useLanguage();
  const text = texts.videoLines[bubble.text];
  const letters = countLetters(bubble.at, time);
  if (letters === 0) return null;
  return (
    <p
      className={`scene-bubble is-${bubble.tone}`}
      style={{top: convertLength(bubble.y)}}
    >
      {text.slice(0, letters)}
      {/* Keep the place of the rest, so that no word changes its line. */}
      <span className="scene-unwritten">{text.slice(letters)}</span>
    </p>
  );
}

/**
 * Draw a card with a text of the game.
 * @return The card, or null before its moment.
 */
function NoteDrawing({
  note,
  time,
}: {
  readonly note: Note;
  readonly time: number;
}): ReactElement | null {
  const {texts} = useLanguage();
  if (time < note.at) return null;
  return (
    <p
      className={`scene-note ${note.isOther ? 'is-other' : ''}`}
      style={{top: convertLength(note.y)}}
    >
      {texts.videoLines[note.text]}
    </p>
  );
}

/**
 * Draw the steps of a repair at a moment.
 * @return The steps.
 */
function StepsDrawing({
  steps,
  time,
}: {
  readonly steps: Steps;
  readonly time: number;
}): ReactElement {
  const done = getStep(steps.done, time, 0);
  return (
    <div className="scene-steps">
      {Array.from({length: steps.total}, (_, i) => (
        <i key={i} className={i < done ? 'is-done' : ''} />
      ))}
    </div>
  );
}

/**
 * Draw who named whom.
 * @return The answers, or null before they appear.
 */
function AnswersDrawing({
  answers,
  time,
}: {
  readonly answers: Answers;
  readonly time: number;
}): ReactElement | null {
  if (time < answers.at) return null;
  return (
    <div className="scene-answers">
      {answers.pairs.map(([from, to]) => (
        <div key={from}>
          <Character color={from} size={ANSWER_SIZE} />
          <svg viewBox="0 0 7 7" shapeRendering="crispEdges">
            <path d={ARROW} fill="#ffc94a" />
          </svg>
          <Character color={to} size={ANSWER_SIZE} />
        </div>
      ))}
    </div>
  );
}

interface Props {
  readonly scene: Scene;
  /** Say how long ago the scene started, in milliseconds. */
  readonly time: number;
}

/**
 * Draw the objects over the characters.
 * @return The drawings.
 */
function Objects({scene, time}: Props): ReactElement {
  const {language, texts} = useLanguage();
  const {cards, votes, lives, frame, codeAt, hasAi, translated, logo} = scene;
  const isEnglish =
    (language === 'en') !== getStep(translated ?? [], time, false);
  const isWithAi = getStep(hasAi ?? [], time, false);
  return (
    <>
      {logo !== undefined && (
        <div className="scene-logo" style={move(0, -getNumber(logo, time))}>
          <Logo />
        </div>
      )}
      {codeAt !== undefined && (
        <div className="scene-code">
          {ROOM_CODE.slice(0, countLetters(codeAt, time, CODE_LETTER_MS))}
        </div>
      )}
      {translated && (
        <div className="scene-languages">
          <span className={isEnglish ? '' : 'is-chosen'}>ES</span>
          <span className={isEnglish ? 'is-chosen' : ''}>EN</span>
        </div>
      )}
      {hasAi && (
        <div className="scene-options">
          <span className={isWithAi ? '' : 'is-chosen'}>{texts.withoutAi}</span>
          <span className={isWithAi ? 'is-chosen' : ''}>{texts.withAi}</span>
        </div>
      )}
      {lives && (
        <div className="scene-lives">
          <Lives lives={getStep(lives.left, time, 0)} max={lives.max} />
        </div>
      )}
      {votes && (
        <div className="scene-votes">
          {votes.map(({at, isAgainst}) => {
            const part = Math.min(1, Math.max(0, (time - at) / VOTE_FALL_MS));
            return (
              <span
                key={at}
                className={isAgainst ? 'is-against' : ''}
                style={{...move(0, (part - 1) * VOTE_FALL), opacity: part}}
              />
            );
          })}
        </div>
      )}
      {cards !== undefined && (
        <div className="scene-cards">
          <span
            className="is-impostor-card"
            style={move(-getNumber(cards, time), 0)}
          >
            {texts.impostor}
          </span>
          <span className="is-ai-card" style={move(getNumber(cards, time), 0)}>
            {texts.ai}
          </span>
        </div>
      )}
      {frame && (
        <div
          className="scene-frame"
          style={{left: convertLength(getStep(frame, time, 0))}}
        />
      )}
    </>
  );
}

/**
 * Draw the scene and its caption. A reader of screens does not find them here:
 * the player says the caption.
 * @return The drawing.
 */
export function SceneDrawing({scene, time}: Props): ReactElement {
  const {language} = useLanguage();
  const other = language === 'es' ? 'en' : 'es';
  const isTranslated = getStep(scene.translated ?? [], time, false);
  const captionLanguage = isTranslated ? other : language;
  return (
    <div className="scene" aria-hidden="true">
      <div className="scene-stage" style={{background: scene.wall}}>
        {scene.actors.map((actor, i) => (
          <ActorDrawing key={i} actor={actor} time={time} />
        ))}
        <div
          className="scene-shade"
          style={{opacity: getNumber(scene.shade ?? 0, time)}}
        />
        <Objects scene={scene} time={time} />
        {scene.steps && <StepsDrawing steps={scene.steps} time={time} />}
        {scene.answers && (
          <AnswersDrawing answers={scene.answers} time={time} />
        )}
        {scene.notes?.map((note) => (
          <NoteDrawing key={note.text} note={note} time={time} />
        ))}
        {scene.bubbles?.map((bubble) => (
          <BubbleDrawing key={bubble.text} bubble={bubble} time={time} />
        ))}
        <div
          className="scene-shade"
          style={{opacity: getNumber(scene.blackout ?? 0, time)}}
        />
      </div>
      <div className="scene-floor" style={{background: scene.floor}} />
      <p className="scene-caption" lang={captionLanguage}>
        {getTexts(captionLanguage).videoCaptions[scene.caption]}
      </p>
    </div>
  );
}
