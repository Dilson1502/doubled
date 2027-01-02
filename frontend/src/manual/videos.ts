/**
 * @file Describe the scenes of the videos: who appears, where and when. The
 * times are milliseconds since the scene starts, and the positions are those of
 * a stage of 270 x 330 whose floor is at the bottom.
 */

import type {Face} from '../components/character.tsx';
import {ROOM_COLORS} from '../components/colors.ts';
import type {Texts} from '../i18n/index.ts';
import type {Color} from '../protocol.ts';
import type {Key, Track} from './timeline.ts';

/** Describe a character of a scene. */
export interface Actor {
  readonly color: Color | 'ai';
  readonly size: number;
  readonly x: Track;
  readonly opacity?: Track;
  readonly face?: Face;
  /** Change from this moment on with a flicker, and end with another face. */
  readonly turns?: {readonly at: number; readonly face: Face};
  readonly hopAt?: number;
}

/** Describe a message that appears letter by letter. */
export interface Bubble {
  readonly text: keyof Texts['videoLines'];
  readonly at: number;
  readonly y: number;
  readonly tone: 'own' | 'other' | 'ai';
}

/** Describe a card with a text of the game, such as the topic. */
export interface Note {
  readonly text: keyof Texts['videoLines'];
  readonly at: number;
  readonly y: number;
  readonly tone: 'main' | 'impostor';
}

/** Describe the steps of a repair, or the repairs of the group. */
export interface Steps {
  readonly total: number;
  readonly done: ReadonlyArray<Key<number>>;
}

/** Describe who named whom. All the answers appear at the same moment. */
export interface Answers {
  readonly at: number;
  readonly pairs: ReadonlyArray<readonly [from: Color, to: Color]>;
}

/** Describe a scene. Only the first four properties are in all of them. */
export interface Scene {
  readonly caption: keyof Texts['videoCaptions'];
  readonly wall: string;
  readonly floor: string;
  readonly actors: readonly Actor[];
  readonly bubbles?: readonly Bubble[];
  readonly notes?: readonly Note[];
  readonly steps?: Steps;
  readonly answers?: Answers;
  /** Darken the characters and the wall, from 0 to 1. */
  readonly shade?: Track;
  /** Bring the two cards from the sides: how far they are. */
  readonly cards?: Track;
  /** Drop each vote at a moment. */
  readonly votes?: ReadonlyArray<{
    readonly at: number;
    readonly isAgainst: boolean;
  }>;
  readonly lives?: {
    readonly max: number;
    readonly left: ReadonlyArray<Key<number>>;
  };
  /** Move the yellow frame from one character to another. */
  readonly frame?: ReadonlyArray<Key<number>>;
  /** Write the code of the room from this moment on. */
  readonly codeAt?: number;
  /** Choose between playing without and with AI. */
  readonly hasAi?: ReadonlyArray<Key<boolean>>;
  /** Show everything in the other language for a while. */
  readonly translated?: ReadonlyArray<Key<boolean>>;
  /** Bring the logo down: how far from its place it is. */
  readonly logo?: Track;
  /** Close the scene in black, from 0 to 1. */
  readonly blackout?: Track;
}

/** Describe a video. */
export interface Video {
  readonly id: keyof Texts['videoTitles'];
  readonly scenes: readonly Scene[];
}

const HALLWAY = ROOM_COLORS.hallway;
const KITCHEN = ROOM_COLORS.kitchen;
const ENGINES = ROOM_COLORS.engines;
const NIGHT = {wall: '#1d1633', floor: '#4a3d80'};

// Place the five friends of the group, from left to right.
const YELLOW: Actor = {color: 'yellow', size: 48, x: 8};
const BLUE: Actor = {color: 'blue', size: 48, x: 60};
const GREEN: Actor = {color: 'green', size: 48, x: 112};
const ORANGE: Actor = {color: 'orange', size: 48, x: 164};
const PINK: Actor = {color: 'pink', size: 48, x: 216};
const FADE: Track = [
  {at: 500, value: 1},
  {at: 1100, value: 0.3},
];

const ABOUT: Video = {
  id: 'about',
  scenes: [
    {
      caption: 'friends',
      ...HALLWAY,
      actors: [
        {
          ...YELLOW,
          x: [
            {at: 700, value: -60},
            {at: 1500, value: 8},
          ],
        },
        {
          ...BLUE,
          x: [
            {at: 550, value: -60},
            {at: 1700, value: 60},
          ],
        },
        {
          ...GREEN,
          x: [
            {at: 400, value: -60},
            {at: 1900, value: 112},
          ],
        },
        {
          ...ORANGE,
          x: [
            {at: 250, value: -60},
            {at: 2100, value: 164},
          ],
        },
        {
          ...PINK,
          x: [
            {at: 100, value: -60},
            {at: 2300, value: 216},
          ],
        },
      ],
    },
    {
      caption: 'impostor',
      ...ENGINES,
      actors: [
        {...YELLOW, opacity: FADE},
        {...BLUE, opacity: FADE},
        {...GREEN, opacity: FADE},
        {...ORANGE, turns: {at: 1300, face: 'impostor'}},
        {...PINK, opacity: FADE},
      ],
    },
    {
      caption: 'alone',
      ...KITCHEN,
      actors: [
        {color: 'blue', size: 88, x: 91},
        {
          color: 'yellow',
          size: 72,
          x: [
            {at: 300, value: 186},
            {at: 1300, value: 280},
          ],
        },
      ],
      shade: [
        {at: 1700, value: 0},
        {at: 1900, value: 0.6},
        {at: 2200, value: 0.1},
        {at: 2600, value: 0.6},
        {at: 3000, value: 0.2},
      ],
    },
    {
      caption: 'replaced',
      ...KITCHEN,
      actors: [{color: 'blue', size: 88, x: 91, turns: {at: 1000, face: 'ai'}}],
      shade: [
        {at: 0, value: 0.2},
        {at: 1000, value: 0.4},
        {at: 1900, value: 0},
      ],
    },
    {
      caption: 'talk',
      ...KITCHEN,
      actors: [
        {color: 'yellow', size: 72, x: 24},
        {color: 'blue', size: 72, x: 174, face: 'ai'},
      ],
      bubbles: [
        {text: 'askMemory', at: 300, y: 40, tone: 'own'},
        {text: 'forgetMemory', at: 2500, y: 112, tone: 'other'},
      ],
    },
    {
      caption: 'motto',
      ...NIGHT,
      actors: [
        YELLOW,
        {...BLUE, face: 'ai'},
        GREEN,
        {...ORANGE, face: 'impostor'},
        PINK,
      ],
      shade: [
        {at: 0, value: 0.9},
        {at: 900, value: 0},
      ],
      logo: [
        {at: 1000, value: 130},
        {at: 1700, value: 0},
      ],
    },
  ],
};

// Repair next to a friend, at both sides of the room.
const REPAIRER: Actor = {color: 'yellow', size: 72, x: 24};
const HELPER: Actor = {color: 'blue', size: 72, x: 174};

const REPAIRS: Video = {
  id: 'repairs',
  scenes: [
    {
      caption: 'takesTwo',
      ...KITCHEN,
      actors: [
        {
          ...REPAIRER,
          x: [
            {at: 200, value: -80},
            {at: 1300, value: 24},
          ],
          hopAt: 3000,
        },
        HELPER,
      ],
      notes: [{text: 'wantsHelp', at: 1500, y: 60, tone: 'main'}],
    },
    {
      caption: 'stayStill',
      ...KITCHEN,
      actors: [REPAIRER, HELPER],
      steps: {
        total: 5,
        done: [
          {at: 0, value: 0},
          {at: 800, value: 1},
          {at: 1500, value: 2},
          {at: 2200, value: 3},
          {at: 2900, value: 4},
          {at: 3600, value: 5},
        ],
      },
      bubbles: [{text: 'askWhere', at: 1200, y: 116, tone: 'other'}],
    },
    {
      caption: 'repairAlone',
      ...ENGINES,
      actors: [{color: 'yellow', size: 88, x: 91}],
      steps: {
        total: 10,
        done: [
          {at: 0, value: 0},
          {at: 1000, value: 1},
          {at: 2000, value: 2},
          {at: 3000, value: 3},
          {at: 4000, value: 4},
        ],
      },
    },
    {
      caption: 'repairSafe',
      ...ENGINES,
      actors: [
        {...REPAIRER, hopAt: 2600},
        {color: 'orange', size: 72, x: 174, face: 'impostor'},
      ],
      steps: {
        total: 5,
        done: [
          {at: 0, value: 2},
          {at: 1200, value: 3},
          {at: 2400, value: 4},
        ],
      },
    },
    {
      caption: 'repairClue',
      ...HALLWAY,
      actors: [
        {...YELLOW, hopAt: 1700},
        {...BLUE, hopAt: 1800},
        {...GREEN, hopAt: 1900},
        {...ORANGE, hopAt: 2000},
        {...PINK, hopAt: 2100},
      ],
      steps: {
        total: 6,
        done: [
          {at: 0, value: 4},
          {at: 700, value: 5},
          {at: 1400, value: 6},
        ],
      },
      notes: [{text: 'clue', at: 2200, y: 116, tone: 'main'}],
    },
    {
      caption: 'sabotage',
      ...ENGINES,
      actors: [
        {color: 'orange', size: 88, x: 91, face: 'impostor', hopAt: 1200},
      ],
      shade: [
        {at: 1500, value: 0},
        {at: 1800, value: 0.5},
        {at: 2400, value: 0},
      ],
      steps: {
        total: 6,
        done: [
          {at: 0, value: 4},
          {at: 1800, value: 3},
        ],
      },
    },
  ],
};

const TOPIC: Video = {
  id: 'topic',
  scenes: [
    {
      caption: 'nameFriend',
      ...HALLWAY,
      actors: [
        {color: 'yellow', size: 56, x: 14},
        {color: 'green', size: 56, x: 76},
        {color: 'orange', size: 56, x: 138},
        {color: 'pink', size: 56, x: 200, hopAt: 3600},
      ],
      notes: [{text: 'topic', at: 300, y: 60, tone: 'main'}],
      frame: [
        {at: 0, value: 72},
        {at: 1900, value: 134},
        {at: 2700, value: 196},
      ],
    },
    {
      caption: 'allAtOnce',
      ...HALLWAY,
      actors: [],
      answers: {
        at: 900,
        pairs: [
          ['yellow', 'pink'],
          ['green', 'pink'],
          ['blue', 'pink'],
          ['orange', 'yellow'],
        ],
      },
    },
    {
      caption: 'otherTopic',
      ...HALLWAY,
      actors: [
        {color: 'yellow', size: 72, x: 24},
        {color: 'orange', size: 72, x: 174, face: 'impostor', hopAt: 2100},
      ],
      notes: [
        {text: 'topic', at: 300, y: 24, tone: 'main'},
        {text: 'similarTopic', at: 1800, y: 118, tone: 'impostor'},
      ],
    },
    {
      caption: 'blendIn',
      ...NIGHT,
      actors: [
        {
          color: 'orange',
          size: 88,
          x: 91,
          face: 'impostor',
          turns: {at: 2400, face: 'human'},
        },
      ],
      notes: [{text: 'warning', at: 300, y: 60, tone: 'impostor'}],
    },
    {
      caption: 'askWhy',
      ...HALLWAY,
      actors: [
        {color: 'yellow', size: 72, x: 24},
        {color: 'orange', size: 72, x: 174},
      ],
      bubbles: [
        {text: 'whyHer', at: 300, y: 40, tone: 'own'},
        {text: 'noReason', at: 2000, y: 112, tone: 'other'},
      ],
    },
    {
      caption: 'aiAnswers',
      ...HALLWAY,
      actors: [
        {color: 'yellow', size: 72, x: 24},
        {color: 'blue', size: 72, x: 174, face: 'ai'},
      ],
      bubbles: [
        {text: 'whyMe', at: 300, y: 40, tone: 'own'},
        {text: 'invented', at: 2000, y: 112, tone: 'ai'},
      ],
    },
  ],
};

const VOTES: Video = {
  id: 'votes',
  scenes: [
    {
      caption: 'twoVotes',
      ...HALLWAY,
      actors: [
        {color: 'orange', size: 80, x: 34, face: 'impostor', hopAt: 1300},
        {color: 'blue', size: 80, x: 156, face: 'ai', hopAt: 1700},
      ],
      cards: [
        {at: 300, value: 160},
        {at: 1100, value: 0},
      ],
    },
    {
      caption: 'half',
      ...HALLWAY,
      actors: [{color: 'blue', size: 88, x: 91, hopAt: 3200}],
      votes: [
        {at: 400, isAgainst: true},
        {at: 1000, isAgainst: true},
        {at: 1600, isAgainst: true},
        {at: 2200, isAgainst: false},
        {at: 2700, isAgainst: false},
      ],
    },
    {
      caption: 'right',
      wall: HALLWAY.wall,
      floor: '#5fd4e8',
      actors: [
        {
          color: 'blue',
          size: 80,
          x: 24,
          face: 'ai',
          opacity: [
            {at: 700, value: 1},
            {at: 1500, value: 0.35},
          ],
        },
        {
          color: 'blue',
          size: 80,
          x: [
            {at: 1500, value: 280},
            {at: 2700, value: 166},
          ],
          hopAt: 2900,
        },
      ],
    },
    {
      caption: 'wrong',
      wall: HALLWAY.wall,
      floor: '#ff6b57',
      actors: [{color: 'green', size: 88, x: 91}],
      lives: {
        max: 2,
        left: [
          {at: 0, value: 2},
          {at: 1400, value: 1},
          {at: 1600, value: 2},
          {at: 1900, value: 1},
        ],
      },
    },
    {
      caption: 'noLives',
      ...ENGINES,
      actors: [
        {
          color: 'yellow',
          size: 88,
          x: [
            {at: 1700, value: 91},
            {at: 2500, value: 165},
            {at: 3900, value: 30},
            {at: 4600, value: 91},
          ],
        },
      ],
      lives: {
        max: 2,
        left: [
          {at: 0, value: 1},
          {at: 900, value: 0},
          {at: 1100, value: 1},
          {at: 1400, value: 0},
        ],
      },
    },
  ],
};

const REPLACED: Video = {
  id: 'replaced',
  scenes: [
    {
      caption: 'taken',
      ...KITCHEN,
      actors: [
        {
          color: 'blue',
          size: 80,
          x: 24,
          opacity: [
            {at: 1800, value: 1},
            {at: 2600, value: 0.45},
          ],
        },
        {
          color: 'blue',
          size: 80,
          x: 166,
          opacity: [
            {at: 600, value: 0},
            {at: 1000, value: 1},
          ],
          turns: {at: 1200, face: 'ai'},
        },
      ],
    },
    {
      caption: 'watch',
      ...KITCHEN,
      actors: [
        {color: 'yellow', size: 72, x: 24},
        {color: 'blue', size: 72, x: 174, face: 'ai'},
      ],
      bubbles: [
        {text: 'askName', at: 400, y: 40, tone: 'own'},
        {text: 'pretend', at: 1900, y: 96, tone: 'ai'},
      ],
    },
    {
      caption: 'predict',
      ...HALLWAY,
      actors: [
        {color: 'yellow', size: 56, x: 14},
        {color: 'green', size: 56, x: 76},
        {color: 'orange', size: 56, x: 138, hopAt: 3200},
        {color: 'pink', size: 56, x: 200},
      ],
      frame: [
        {at: 0, value: 10},
        {at: 800, value: 72},
        {at: 1500, value: 196},
        {at: 2300, value: 134},
      ],
    },
    {
      caption: 'comeBack',
      wall: HALLWAY.wall,
      floor: '#9be05a',
      actors: [
        {
          color: 'blue',
          size: 88,
          x: 91,
          face: 'ai',
          turns: {at: 1000, face: 'human'},
          hopAt: 2200,
        },
      ],
    },
  ],
};

// Follow the order of the screens: the options come before the code.
const HOST: Video = {
  id: 'host',
  scenes: [
    {
      caption: 'chooseAi',
      ...NIGHT,
      actors: [
        {
          color: 'ai',
          size: 88,
          x: 91,
          face: 'ai',
          opacity: [
            {at: 1700, value: 0},
            {at: 2300, value: 1},
          ],
        },
      ],
      hasAi: [
        {at: 0, value: false},
        {at: 1600, value: true},
      ],
    },
    {
      caption: 'chooseLives',
      ...NIGHT,
      actors: [{color: 'yellow', size: 88, x: 91, hopAt: 2600}],
      lives: {
        max: 3,
        left: [
          {at: 0, value: 0},
          {at: 700, value: 1},
          {at: 1400, value: 2},
          {at: 2100, value: 3},
        ],
      },
    },
    {
      caption: 'shareCode',
      ...NIGHT,
      actors: [{color: 'yellow', size: 72, x: 99, hopAt: 2300}],
      codeAt: 300,
    },
    {
      caption: 'chooseLanguage',
      ...NIGHT,
      actors: [
        {color: 'yellow', size: 80, x: 24, hopAt: 1500},
        {color: 'green', size: 80, x: 166},
      ],
      translated: [
        {at: 0, value: false},
        {at: 1500, value: true},
        {at: 3700, value: false},
      ],
    },
    {
      caption: 'start',
      ...HALLWAY,
      actors: [
        {...YELLOW, hopAt: 700},
        {...BLUE, hopAt: 1000},
        {...GREEN, hopAt: 1300},
        {...ORANGE, hopAt: 1600},
        {...PINK, hopAt: 1900},
      ],
      blackout: [
        {at: 4000, value: 0},
        {at: 4700, value: 1},
      ],
    },
  ],
};

/** Hold every video, in the order in which they are offered. */
export const VIDEOS: readonly Video[] = [
  ABOUT,
  REPAIRS,
  TOPIC,
  VOTES,
  REPLACED,
  HOST,
];
