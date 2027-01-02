/**
 * @file Prepare the state of each screen, to look at it without playing. Open
 * the page with ?scene= and one of these names.
 */

import type {
  ChatLine,
  LobbyView,
  PlayerView,
  RevealedEnemy,
  Secrets,
  Station,
} from '../protocol.ts';
import {openMatch} from '../services/apply_event.ts';
import {EMPTY_STATE} from '../services/game.ts';
import type {GameState, MatchState} from '../services/game.ts';
import {BLUE, CAST, EXTRAS, GREEN, ORANGE, OWN, PINK, PURPLE} from './cast.ts';

const SECOND_MS = 1000;
const HOUR_MS = 3_600_000;
const QUOTA_HOURS = 5;
const NUMBERS = {
  minPlayers: 4,
  goal: 6,
  otherTopics: 3,
  repairs: 3,
  shortMatch: 3,
  longMatch: 5,
  lastRound: 4,
};
/** Show these seconds on each clock, as in the design. */
const LEFT = {
  map: 75,
  talk: 18,
  topic: 14,
  repair: 2,
  meeting: 72,
  vote: 15,
  result: 11,
  wait: 45,
};

const LIFELESS: Partial<Secrets> = {lives: 0, can_vote: false};
const IMPOSTOR: Partial<Secrets> = {
  role: 'impostor',
  can_act: true,
  impostor: OWN,
};

/**
 * Create a waiting room.
 * @param change What is different from the usual one.
 * @return The room, with this player as the host.
 */
export function createLobby(change: Partial<LobbyView> = {}): LobbyView {
  return {
    code: 'K7QX',
    mode: 'group',
    options: {lives: 2, ais: 1},
    allowed_ais: [0, 1],
    seats: CAST.map(({id, name, color}) => ({
      name,
      color,
      is_host: id === OWN,
      is_ready: true,
    })),
    own_seat: 0,
    can_start: true,
    ...change,
  };
}

/**
 * Write a line of the chat.
 * @param character Who says it.
 * @param text What it says.
 * @param room Where, or null in a meeting.
 * @return The line.
 */
function writeLine(
  character: string,
  text: string,
  room: ChatLine['room'] = null,
): ChatLine {
  return {character, text, room, said_at_ms: 0};
}

/**
 * Create what this player sees.
 * @param seconds Time left of the phase.
 * @param own What is different in the secrets of the player.
 * @param change What is different from the usual view.
 * @return The view.
 */
export function createView(
  seconds: number,
  own: Partial<Secrets> = {},
  change: Partial<PlayerView> = {},
): PlayerView {
  const now = Date.now();
  return {
    mode: 'group',
    phase: 'map',
    phase_ends_at_ms: now + seconds * SECOND_MS,
    now_ms: now,
    round: 2,
    rounds: NUMBERS.longMatch,
    repairs: NUMBERS.repairs,
    repairs_goal: NUMBERS.goal,
    clue: null,
    repaired_rooms: [],
    encounter_ends_at_ms: null,
    room_repair: null,
    other_topics: NUMBERS.otherTopics,
    answers: [],
    votes: ['impostor', 'ai'],
    own: {
      character: OWN,
      role: 'crew',
      standing: 'playing',
      lives: 2,
      can_vote: true,
      can_act: false,
      impostor: null,
      ais: [],
      topic: null,
      has_other_topic: false,
      topic_answer: null,
      both_topics: null,
      ...own,
    },
    characters: CAST.map(({id, name, color}) => ({
      id,
      name,
      color,
      status: 'in_play',
    })),
    positions: CAST.filter(({id}) => id === OWN || id === BLUE).map(
      ({id, tile}) => ({character: id, tile}),
    ),
    chat: [],
    ...change,
  };
}

/**
 * Invent whom each character names.
 * @param people Identifiers of who answers.
 * @return The answers. The last one does not answer.
 */
export function createAnswers(
  people: ReadonlyArray<string>,
): PlayerView['answers'] {
  return people.map((character, i) => {
    const named = character === PURPLE ? OWN : PURPLE;
    return {
      character,
      named: i > 0 && i === people.length - 1 ? null : named,
    };
  });
}

/** Hold the topics of the scenes. */
const TOPIC = {group: 'late_to_wedding', impostor: 'forget_birthday'};

/**
 * Create the moment of the topic.
 * @param own What is different in the secrets of the player.
 * @param change What is different from the usual view.
 * @return The state.
 */
function showTopic(
  own: Partial<Secrets> = {},
  change: Partial<PlayerView> = {},
): Partial<GameState> {
  const secrets = {topic: TOPIC.group, ...own};
  return showMatch(
    createView(LEFT.topic, secrets, {phase: 'topic', ...change}),
  );
}

/**
 * Show a conversation during a repair.
 * @param own What is different in the secrets of the player.
 * @param characters Who repairs, or who asks for help.
 * @param isGoing Whether the repair has started.
 * @return The state.
 */
function showRepair(
  own: Partial<Secrets>,
  characters: ReadonlyArray<string>,
  isGoing: boolean,
): Partial<GameState> {
  const endsAt = Date.now() + LEFT.repair * SECOND_MS;
  const repair = {characters, ends_at_ms: isGoing ? endsAt : null};
  return showMatch(
    createView(LEFT.talk, own, {chat: TALK.slice(0, 2), room_repair: repair}),
  );
}

/**
 * Take some characters out of play.
 * @param ids Identifiers of the characters.
 * @return Every character.
 */
function eliminate(...ids: string[]): PlayerView['characters'] {
  return createView(0).characters.map((person) =>
    ids.includes(person.id) ? {...person, status: 'eliminated'} : person,
  );
}

/**
 * Fill the match with the most people that fit.
 * @return Every character.
 */
function createEight(): PlayerView['characters'] {
  const extras = EXTRAS.map(({id, name, color}) => ({
    id,
    name,
    color,
    status: 'in_play' as const,
  }));
  return [...createView(0).characters, ...extras];
}

const TALK: ReadonlyArray<ChatLine> = [
  writeLine(OWN, 'hey nico, where were you?', 'kitchen'),
  writeLine(BLUE, 'in engines with caro, all normal', 'kitchen'),
  writeLine(OWN, 'and what did you tell me in round 1?', 'kitchen'),
  writeLine(
    BLUE,
    'ugh i dont even remember lol why, you suspect me?',
    'kitchen',
  ),
];
const DISCUSSION: ReadonlyArray<ChatLine> = [
  writeLine(ORANGE, 'Affirmative. I saw nobody in Engines.'),
  writeLine(BLUE, 'beto is talking so weird, watch out'),
  writeLine(OWN, 'nico did not remember round 1'),
];

const PAST_TOPICS = [
  [TOPIC.group, TOPIC.impostor, PINK],
  ['burnt_rice', 'burnt_rice', PURPLE],
  ['asleep_at_movies', 'asleep_in_class', BLUE],
  ['ten_cats', 'talk_to_plants', null],
] as const;

/**
 * Create the state of a screen of the match.
 * @param view What the player sees.
 * @param change What is different in the state.
 * @param lobby The room it comes from.
 * @return The state.
 */
function showMatch(
  view: PlayerView,
  change: Partial<MatchState> = {},
  lobby: LobbyView = createLobby(),
): Partial<GameState> {
  return {lobby, match: {...openMatch(view, view.now_ms), ...change}};
}

/**
 * Create the state of one of the endings.
 * @param hasImpostorWon Whether the impostor was never found.
 * @param hasAiWon Whether the AI was never found.
 * @return The state.
 */
function showEnding(
  hasImpostorWon: boolean,
  hasAiWon: boolean,
): Partial<GameState> {
  const enemies: RevealedEnemy[] = [
    {
      character: ORANGE,
      role: 'impostor',
      has_won: hasImpostorWon,
      replaced_round: null,
      expelled_round: hasImpostorWon ? null : NUMBERS.lastRound,
      lines: [],
    },
    {
      character: BLUE,
      role: 'ai',
      has_won: hasAiWon,
      replaced_round: 1,
      expelled_round: hasAiWon ? null : 2,
      lines: [TALK, DISCUSSION].flatMap((lines) =>
        lines.filter(({character}) => character === BLUE).slice(-1),
      ),
    },
  ];
  const hasCrewWon = !hasImpostorWon && !hasAiWon;
  const topics = PAST_TOPICS.map(([group, impostor, named], i) => ({
    round: i + 1,
    group,
    impostor,
    named,
  }));
  return showMatch(createView(0, {}, {phase: 'reveal'}), {
    ending: {
      v: 1,
      gen: 1,
      n: 1,
      type: 'ended',
      crew_has_won: hasCrewWon,
      enemies,
      topics,
    },
  });
}

/**
 * Create the state of the room when there is no AI available.
 * @param reason Which limit it is.
 * @param waitMs Time until there is more, in milliseconds.
 * @return The state.
 */
function showQuota(reason: 'day' | 'pace', waitMs: number): Partial<GameState> {
  const retry = Date.now() + waitMs;
  return {
    lobby: createLobby(),
    problem: {
      code: 'ai_quota',
      quota: {reason, max_ais: 0, retry_at_ms: retry},
    },
  };
}

/** Copy the notice of backend/src/config/rules.py. */
const CLOSING_NOTICE_MS = 120_000;

/** Create the state of each screen. An empty one opens the first screen. */
export const SCENES = {
  home: () => ({}),
  setup: () => ({}),
  notice: () => ({}),
  interview: () => {
    const {seats} = createLobby();
    return {
      lobby: createLobby({
        can_start: false,
        seats: seats.map((seat, i) => ({...seat, is_ready: i > 0})),
      }),
    };
  },
  lobby_host: () => {
    const {seats} = createLobby();
    return {
      lobby: createLobby({
        can_start: false,
        seats: seats.map((seat) => ({
          ...seat,
          is_ready: seat.color !== 'purple',
        })),
      }),
    };
  },
  lobby_eight: () => {
    const {seats} = createLobby();
    const extras = EXTRAS.map(({name, color}) => ({
      name,
      color,
      is_host: false,
      is_ready: true,
    }));
    return {lobby: createLobby({seats: [...seats, ...extras]})};
  },
  lobby_guest: () => ({lobby: createLobby({own_seat: 1})}),
  quota_day: () => showQuota('day', QUOTA_HOURS * HOUR_MS),
  quota_pace: () => showQuota('pace', LEFT.wait * SECOND_MS),
  role_crew: () => showMatch(createView(LEFT.map, {}, {round: 1})),
  role_impostor: () => showMatch(createView(LEFT.map, IMPOSTOR, {round: 1})),
  role_only_ai: () =>
    showMatch(
      createView(
        LEFT.map,
        {lives: 1},
        {
          round: 1,
          rounds: NUMBERS.shortMatch,
          votes: ['ai'],
          characters: createView(0).characters.slice(0, NUMBERS.minPlayers),
        },
      ),
    ),
  map: () => showMatch(createView(LEFT.map)),
  map_impostor: () => showMatch(createView(LEFT.map, IMPOSTOR)),
  encounter: () => showMatch(createView(LEFT.talk, {}, {chat: TALK})),
  encounter_impostor: () =>
    showMatch(createView(LEFT.talk, IMPOSTOR, {chat: TALK})),
  encounter_invited: () => showRepair({}, [BLUE], false),
  encounter_waiting: () => showRepair({}, [OWN], false),
  encounter_repair: () => showRepair({}, [OWN, BLUE], true),
  encounter_repair_impostor: () => showRepair(IMPOSTOR, [OWN, BLUE], true),
  topic: () => showTopic(),
  topic_other: () =>
    showTopic({...IMPOSTOR, topic: TOPIC.impostor, has_other_topic: true}),
  topic_same: () => showTopic(IMPOSTOR),
  topic_eight: () => showTopic({}, {characters: createEight()}),
  topic_replaced: () =>
    showTopic({standing: 'replaced', ais: [OWN], topic_answer: PURPLE}),
  topic_eliminated: () =>
    showTopic(
      {
        standing: 'eliminated',
        impostor: ORANGE,
        ais: [BLUE],
        topic: null,
        both_topics: TOPIC,
      },
      {characters: eliminate(OWN)},
    ),
  meeting_eight: () => {
    const characters = createEight();
    const answers = createAnswers(characters.map(({id}) => id));
    return showMatch(
      createView(
        LEFT.meeting,
        {},
        {phase: 'meeting', characters, answers, chat: DISCUSSION},
      ),
    );
  },
  meeting: () =>
    showMatch(
      createView(
        LEFT.meeting,
        {},
        {
          phase: 'meeting',
          characters: eliminate(PINK),
          answers: createAnswers([OWN, BLUE, GREEN, ORANGE, PURPLE]),
          chat: DISCUSSION,
        },
      ),
      {eliminated: [PINK]},
    ),
  vote: () =>
    showMatch(
      createView(LEFT.vote, {}, {phase: 'vote', characters: eliminate(PINK)}),
    ),
  vote_eight: () =>
    showMatch(
      createView(LEFT.vote, {}, {phase: 'vote', characters: createEight()}),
    ),
  no_vote: () => showMatch(createView(LEFT.vote, LIFELESS, {phase: 'vote'})),
  result: () =>
    showMatch(createView(LEFT.result, {lives: 1}, {phase: 'result'}), {
      livesBeforeVote: 2,
      votes: {
        v: 1,
        gen: 1,
        n: 1,
        type: 'votes',
        ai: {
          votes: {[BLUE]: 3, [PURPLE]: 1},
          nobody: 1,
          accused: BLUE,
          is_right: true,
        },
        impostor: {
          votes: {[GREEN]: 3},
          nobody: 2,
          accused: GREEN,
          is_right: false,
        },
      },
    }),
  replaced: () => {
    const [asked, , again, answer] = TALK;
    const chat = [asked, again, answer].flatMap((line) =>
      line ? [{...line, character: line.character === OWN ? PURPLE : OWN}] : [],
    );
    return showMatch(
      createView(LEFT.meeting, {standing: 'replaced', ais: [OWN]}, {chat}),
      {hits: 2, prediction: ORANGE},
    );
  },
  eliminated: () =>
    showMatch(
      createView(
        LEFT.meeting,
        {standing: 'eliminated', impostor: ORANGE, ais: [BLUE]},
        {
          characters: eliminate(OWN),
          chat: [
            writeLine(ORANGE, 'Affirmative. I saw nobody.', 'engines'),
            writeLine(BLUE, 'beto is talking so weird', 'kitchen'),
            writeLine(GREEN, 'lol yes, like a robot', 'kitchen'),
          ],
        },
      ),
      {hits: 2, prediction: ORANGE},
    ),
  ending_crew: () => showEnding(false, false),
  ending_impostor: () => showEnding(true, false),
  ending_ai: () => showEnding(false, true),
  ending_both: () => showEnding(true, true),
  offline: () => ({...showMatch(createView(LEFT.map)), link: 'lost'}),
  closing: () => ({
    lobby: createLobby(),
    closesAtMs: Date.now() + CLOSING_NOTICE_MS,
  }),
  closing_map: () => ({
    ...showMatch(createView(LEFT.map)),
    closesAtMs: Date.now() + CLOSING_NOTICE_MS,
  }),
  closed: () => ({wasClosed: true}),
  elsewhere: () => ({...showMatch(createView(LEFT.map)), link: 'elsewhere'}),
} satisfies Record<string, () => Partial<GameState>>;

/** Name each screen that can be opened on its own. */
export type SceneName = keyof typeof SCENES;

/**
 * Tell whether a text names a screen.
 * @param text The text.
 * @return Whether it does.
 */
export function isScene(text: string): text is SceneName {
  return Object.hasOwn(SCENES, text);
}

/**
 * Prepare the state of a screen.
 * @param name Name of the screen.
 * @param station The station.
 * @return The state.
 */
export function openScene(name: SceneName, station: Station): GameState {
  return {...EMPTY_STATE, isSimulated: true, station, ...SCENES[name]()};
}
