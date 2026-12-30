/**
 * @file Draw the station and the characters in sight, with this player in the
 * center.
 */

import {memo, useMemo} from 'react';
import type {
  CSSProperties,
  KeyboardEvent,
  MouseEvent,
  ReactElement,
} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {Station, Tile, Zone} from '../protocol.ts';
import type {MatchState} from '../services/game.ts';
import {listInPlay, locateCharacter} from '../services/match.ts';
import {
  drawBlock,
  findTile,
  getZone,
  isFree,
  isSameTile,
  listTiles,
  measureMap,
  projectTile,
  separateCharacters,
} from '../services/station_map.ts';
import type {Point} from '../services/station_map.ts';
import {Character} from './character.tsx';
import {COLORS, TILE_COLORS} from './colors.ts';
import {WALK_MS, useNow} from './use_now.ts';

const WALL_HEIGHT = 18;
const OUTER_WALL_HEIGHT = 64;
const WINDOW_BOTTOM = 24;
const WINDOW_TOP = 48;
const BASE_HEIGHT = 16;
const DEFAULT_STEP_MS = 280;

// Darken the rooms where the player is not.
const LIGHT = 1;
const SHADE = 0.32;
const DARKNESS = '#120d24';
const FACE_LIGHT = {left: 0.72, right: 0.52};
const PERCENT = 100;

// Leave room between layers for the characters of the same diagonal.
const LAYER = 10;
const DEPTHS = {own: 5, front: 3, back: 2};
const CHARACTER_SIZE = 48;
const LABEL_WIDTH = 80;
const CHARACTER_RISE = 66;
const CENTER = 0.5;

const LEFT_WINDOWS = [
  {from: 1, to: 3},
  {from: 7, to: 9},
  {from: 15, to: 16},
];
const RIGHT_WINDOWS = [
  {from: 7, to: 9},
  {from: 12, to: 14},
];
const STEPS: Readonly<Record<string, Tile>> = {
  ArrowUp: {x: 0, y: -1},
  ArrowDown: {x: 0, y: 1},
  ArrowLeft: {x: -1, y: 0},
  ArrowRight: {x: 1, y: 0},
};

/**
 * Darken a color.
 * @param color The color.
 * @param light How much of it stays, from 0 to 1.
 * @return The color, in the syntax of CSS.
 */
function shadeColor(color: string, light: number): string {
  return `color-mix(in srgb, ${color} ${light * PERCENT}%, ${DARKNESS})`;
}

/**
 * Draw a band of the outer wall, or its windows.
 * @param project Finds the point of the wall at a distance from the corner.
 * @param from First distance, in tiles.
 * @param to Last distance.
 * @param bottom Height of the lower side, in pixels.
 * @param top Height of the upper side.
 * @return A path of SVG.
 */
function drawBand(
  project: (distance: number) => Point,
  from: number,
  to: number,
  bottom: number,
  top: number,
): string {
  const start = project(from);
  const end = project(to);
  return (
    `M${start.x} ${start.y - bottom}L${end.x} ${end.y - bottom}` +
    `L${end.x} ${end.y - top}L${start.x} ${start.y - top}z`
  );
}

interface GroundProps {
  readonly station: Station;
  readonly zone: Zone;
}

/**
 * Draw the outer walls and the floor.
 * @return The drawing.
 */
const Ground = memo(function Ground({
  station,
  zone,
}: GroundProps): ReactElement {
  const {width, height} = station;
  const floors = useMemo(() => {
    const paths = new Map<string, {zone: Zone; odd: 0 | 1; path: string}>();
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const tile = {x, y};
        const place = getZone(station, tile);
        const odd = (x + y) % 2 === 0 ? 0 : 1;
        const key = `${place} ${odd}`;
        const before = paths.get(key)?.path ?? '';
        const path = before + drawBlock(station, tile, 0).top;
        paths.set(key, {zone: place, odd, path});
      }
    }
    return [...paths.entries()];
  }, [station, width, height]);

  const projectLeft = (y: number) => projectTile(station, {x: 0, y});
  const projectRight = (x: number) => projectTile(station, {x, y: 0});
  const west = projectTile(station, {x: 0, y: height});
  const south = projectTile(station, {x: width, y: height});
  const east = projectTile(station, {x: width, y: 0});
  const size = measureMap(station);
  return (
    <svg
      className="ground"
      width={size.x}
      height={size.y}
      viewBox={`0 0 ${size.x} ${size.y}`}
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <path
        d={
          `M${west.x} ${west.y}v${BASE_HEIGHT}` +
          `L${south.x} ${south.y + BASE_HEIGHT}` +
          `L${east.x} ${east.y + BASE_HEIGHT}v-${BASE_HEIGHT}` +
          `L${south.x} ${south.y}z`
        }
        fill="#0a0717"
      />
      <path
        d={drawBand(projectLeft, 0, height, 0, OUTER_WALL_HEIGHT)}
        fill="#4a3d80"
      />
      <path
        d={drawBand(projectRight, 0, width, 0, OUTER_WALL_HEIGHT)}
        fill="#3a2f68"
      />
      <path
        d={[
          ...LEFT_WINDOWS.map(({from, to}) =>
            drawBand(projectLeft, from, to, WINDOW_BOTTOM, WINDOW_TOP),
          ),
          ...RIGHT_WINDOWS.map(({from, to}) =>
            drawBand(projectRight, from, to, WINDOW_BOTTOM, WINDOW_TOP),
          ),
        ].join('')}
        fill="#5fd4e8"
      />
      {floors.map(([key, {zone: place, odd, path}]) => (
        <path
          key={key}
          d={path}
          style={{
            fill: shadeColor(
              TILE_COLORS[place][odd],
              place === zone ? LIGHT : SHADE,
            ),
          }}
        />
      ))}
    </svg>
  );
});

interface BlockProps {
  readonly station: Station;
  readonly tile: Tile;
  readonly height: number;
  readonly colors: {
    readonly top: string;
    readonly left: string;
    readonly right: string;
  };
}

/**
 * Draw a wall or a tile of a piece of furniture.
 * @return The drawing, in the layer of its diagonal.
 */
function Block({station, tile, height, colors}: BlockProps): ReactElement {
  const faces = drawBlock(station, tile, height);
  return (
    <svg
      className="block"
      width="1"
      height="1"
      shapeRendering="crispEdges"
      aria-hidden="true"
      style={{zIndex: (tile.x + tile.y) * LAYER + 1}}
    >
      <path d={faces.left} style={{fill: colors.left}} />
      <path d={faces.right} style={{fill: colors.right}} />
      <path d={faces.top} style={{fill: colors.top}} />
    </svg>
  );
}

/**
 * Draw the inner walls and the furniture.
 * @return The drawings.
 */
const Blocks = memo(function Blocks({
  station,
  zone,
}: GroundProps): ReactElement {
  const walls = {top: '#8a7bd0', left: '#5a4c9a', right: '#463a7c'};
  return (
    <>
      {station.walls.map((tile) => (
        <Block
          key={`${tile.x} ${tile.y}`}
          station={station}
          tile={tile}
          height={WALL_HEIGHT}
          colors={walls}
        />
      ))}
      {station.furniture.flatMap((item) =>
        listTiles(item).map((tile) => {
          const light = getZone(station, tile) === zone ? LIGHT : SHADE;
          return (
            <Block
              key={`${tile.x} ${tile.y}`}
              station={station}
              tile={tile}
              height={item.height}
              colors={{
                top: shadeColor(item.color, light),
                left: shadeColor(item.color, light * FACE_LIGHT.left),
                right: shadeColor(item.color, light * FACE_LIGHT.right),
              }}
            />
          );
        }),
      )}
    </>
  );
});

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly onWalk: (to: Tile) => void;
}

/**
 * Draw the map, which moves so that this player stays in the center.
 * @return The map.
 */
export function Stage({station, match, onWalk}: Props): ReactElement {
  const {texts} = useLanguage();
  const now = useNow(WALK_MS);
  const own = match.view.own.character;
  const center = {
    x: Math.floor(station.width / 2),
    y: Math.floor(station.height / 2),
  };
  const place = locateCharacter(match, own, now) ?? center;
  const zone = getZone(station, place);
  const corner = projectTile(station, place);
  const size = measureMap(station);
  const walk = match.walks[own];
  const goal = walk?.path.at(-1);

  const people = listInPlay(match).flatMap((person) => {
    const tile = locateCharacter(match, person.id, now);
    if (!tile) return [];
    const last = match.walks[person.id]?.path.at(-1);
    return {
      person,
      tile,
      isWalking: last !== undefined && !isSameTile(last, tile),
    };
  });
  // Start with this player, who always stays in the center of the tile.
  people.sort(
    (a, b) => Number(b.person.id === own) - Number(a.person.id === own),
  );
  const moves = separateCharacters(
    new Map(
      people
        .filter(({isWalking}) => !isWalking)
        .map(({person, tile}) => [person.id, tile]),
    ),
  );

  const press = (event: MouseEvent<HTMLButtonElement>) => {
    // Ignore the click that the browser invents for the Enter key.
    if (event.detail === 0) return;
    const box = event.currentTarget.getBoundingClientRect();
    const scale = box.width / size.x;
    onWalk(
      findTile(station, {
        x: (event.clientX - box.left) / scale,
        y: (event.clientY - box.top) / scale,
      }),
    );
  };

  const walkWithKeys = (event: KeyboardEvent) => {
    const step = STEPS[event.key];
    if (!step) return;
    event.preventDefault();
    const next = {x: place.x + step.x, y: place.y + step.y};
    if (isFree(station, next)) onWalk(next);
  };

  return (
    <div
      className="stage"
      style={
        {'--step': `${walk?.step_ms ?? DEFAULT_STEP_MS}ms`} as CSSProperties
      }
    >
      <div
        className="station"
        style={{
          width: size.x,
          height: size.y,
          transform: `translate(${-corner.x}px, ${-corner.y}px)`,
        }}
      >
        <Ground station={station} zone={zone} />
        {goal && !isSameTile(goal, place) && (
          <svg
            className="ground"
            width={size.x}
            height={size.y}
            aria-hidden="true"
          >
            <path
              d={drawBlock(station, goal, 0).top}
              fill="none"
              stroke="#ffc94a"
              strokeWidth="3"
            />
          </svg>
        )}
        <button
          type="button"
          className="touch"
          aria-label={texts.mapLabel}
          onClick={press}
          onKeyDown={walkWithKeys}
        />
        <Blocks station={station} zone={zone} />
        {people.map(({person, tile, isWalking}) => {
          const point = projectTile(station, tile);
          const move = moves.get(person.id) ?? {x: 0, y: 0};
          const isOwn = person.id === own;
          const others = move.y < 0 ? 'back' : 'front';
          const depth = isOwn ? 'own' : others;
          const isUp = isWalking && (tile.x + tile.y) % 2 === 0;
          return (
            <div
              key={person.id}
              className="walker"
              style={{
                width: LABEL_WIDTH,
                transform:
                  `translate(${point.x + move.x - LABEL_WIDTH * CENTER}px, ` +
                  `${point.y + move.y - CHARACTER_RISE}px)`,
                // Put this player in front of who shares the tile.
                zIndex: (tile.x + tile.y) * LAYER + DEPTHS[depth],
              }}
            >
              <span style={{color: COLORS[person.color]}}>
                {isOwn ? texts.you : person.name}
              </span>
              <div className={isUp ? 'step-up' : ''}>
                <Character color={person.color} size={CHARACTER_SIZE} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
