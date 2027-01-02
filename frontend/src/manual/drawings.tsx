/**
 * @file Draw the picture of each page of the manual.
 */

import type {ReactElement, ReactNode} from 'react';

import {Character} from '../components/character.tsx';
import {ROOM_COLORS, TILE_COLORS} from '../components/colors.ts';
import {Lives} from '../components/lives.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {Zone} from '../protocol.ts';

/** Name a page of the manual. */
export type PageName = keyof Texts['manualPages'];

const ARROW = 'M3 0h1v1h1v1h1v1h1v1h-1v1h-1v1h-1v1h-1v-3h-3v-1h3z';
// Repeat the durations of `backend/src/config/rules.py`, in seconds.
const PHASE_SECONDS = {map: 75, topic: 20, meeting: 90, vote: 20, result: 15};
const ROOMS: readonly Zone[] = ['laboratory', 'kitchen', 'engines', 'storage'];

/**
 * Draw an arrow to the right.
 * @return The arrow.
 */
function Arrow(): ReactElement {
  return (
    <svg
      width="42"
      height="42"
      viewBox="0 0 7 7"
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <path d={ARROW} fill="#ffc94a" />
    </svg>
  );
}

/**
 * Draw a room with some characters on its floor.
 * @return The room.
 */
function Floor({
  zone,
  children,
}: {
  readonly zone: Zone;
  readonly children: ReactNode;
}): ReactElement {
  const {wall, floor} = ROOM_COLORS[zone];
  return (
    <div className="picture-floor" style={{background: wall}}>
      <div>{children}</div>
      <div style={{background: floor}} />
    </div>
  );
}

/**
 * Draw the crew and its two enemies.
 * @return The picture.
 */
function GoalPicture(): ReactElement {
  const {texts} = useLanguage();
  return (
    <Floor zone="hallway">
      <Character color="yellow" size={64} />
      <div className="picture-named is-impostor">
        <Character color="orange" size={64} face="impostor" />
        <span>{texts.impostor}</span>
      </div>
      <Character color="green" size={64} />
      <div className="picture-named is-ai">
        <Character color="blue" size={64} face="ai" />
        <span>{texts.ai}</span>
      </div>
    </Floor>
  );
}

/**
 * Draw the phases of a round and how long each one takes.
 * @return The picture.
 */
function RoundPicture(): ReactElement {
  const {texts} = useLanguage();
  const icons = {
    map: <Character color="yellow" size={48} />,
    topic: <b className="picture-question">?</b>,
    meeting: (
      <span className="picture-lines">
        <i />
        <i />
        <i />
      </span>
    ),
    vote: (
      <span className="picture-ballots">
        <i />
        <i />
      </span>
    ),
    result: <Lives lives={1} max={2} size={24} />,
  };
  const phases = ['map', 'topic', 'meeting', 'vote', 'result'] as const;
  return (
    <div className="picture-phases">
      {phases.map((phase) => (
        <div key={phase} className={`is-${phase}`}>
          <div>{icons[phase]}</div>
          <span>{texts.phases[phase]}</span>
          <b>{PHASE_SECONDS[phase]} s</b>
        </div>
      ))}
    </div>
  );
}

/**
 * Draw three friends who name the same one, and the impostor, who does not.
 * @return The picture.
 */
function TopicPicture(): ReactElement {
  const answers = [
    ['yellow', 'purple', false],
    ['green', 'purple', false],
    ['blue', 'purple', false],
    ['orange', 'pink', true],
  ] as const;
  return (
    <div className="picture-answers">
      {answers.map(([from, to, isImpostor]) => (
        <div key={from} className={isImpostor ? 'is-other' : ''}>
          <Character
            color={from}
            size={40}
            face={isImpostor ? 'impostor' : 'human'}
          />
          <Arrow />
          <Character color={to} size={40} />
        </div>
      ))}
    </div>
  );
}

/**
 * Draw the rooms of the station, and two people alone in one.
 * @return The picture.
 */
function MapPicture(): ReactElement {
  const {texts} = useLanguage();
  return (
    <div className="picture-map">
      {ROOMS.map((zone) => {
        const isHere = zone === 'kitchen';
        return (
          <div
            key={zone}
            className={isHere ? 'is-here' : ''}
            style={{
              background: isHere
                ? TILE_COLORS[zone][0]
                : ROOM_COLORS[zone].wall,
              borderColor: isHere ? undefined : TILE_COLORS[zone][0],
            }}
          >
            <span>{texts.zones[zone]}</span>
            {isHere && (
              <div>
                <Character color="yellow" size={40} />
                <Character color="blue" size={40} />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/**
 * Draw the two votes and the life that a mistake costs.
 * @return The picture.
 */
function VotesPicture(): ReactElement {
  const {texts} = useLanguage();
  return (
    <div className="picture-votes">
      <div className="pair">
        <div className="picture-card is-impostor">
          <Character color="orange" size={48} face="impostor" />
          <span>{texts.impostor}</span>
        </div>
        <div className="picture-card is-ai">
          <Character color="blue" size={48} face="ai" />
          <span>{texts.ai}</span>
        </div>
      </div>
      <div className="picture-loss">
        <Lives lives={2} max={2} size={36} />
        <Arrow />
        <Lives lives={1} max={2} size={36} />
      </div>
    </div>
  );
}

/**
 * Draw the impostor alone with somebody.
 * @return The picture.
 */
function ImpostorPicture(): ReactElement {
  return (
    <Floor zone="engines">
      <Character color="orange" size={96} face="impostor" />
      <Character color="pink" size={96} />
    </Floor>
  );
}

/**
 * Draw a person and the AI that takes their place.
 * @return The picture.
 */
function OutPicture(): ReactElement {
  return (
    <Floor zone="kitchen">
      <Character color="blue" size={96} />
      <div className="picture-between">
        <Arrow />
      </div>
      <Character color="blue" size={96} face="ai" />
    </Floor>
  );
}

/**
 * Draw the choice of the host between playing without and with AI.
 * @return The picture.
 */
function HostPicture(): ReactElement {
  const {texts} = useLanguage();
  return (
    <div className="picture-choice">
      {[false, true].map((hasAi) => (
        <div key={String(hasAi)} className={hasAi ? 'is-chosen' : ''}>
          <b>{hasAi ? texts.withAi : texts.withoutAi}</b>
          <div>{hasAi && <Character color="ai" size={56} face="ai" />}</div>
          <span>
            {texts.players}
            <br />
            {texts.playersRange}
          </span>
        </div>
      ))}
    </div>
  );
}

/** Hold the picture of each page, in the order of the manual. */
export const PICTURES: Readonly<Record<PageName, () => ReactElement>> = {
  goal: GoalPicture,
  round: RoundPicture,
  topic: TopicPicture,
  map: MapPicture,
  votes: VotesPicture,
  impostor: ImpostorPicture,
  out: OutPicture,
  host: HostPicture,
};
