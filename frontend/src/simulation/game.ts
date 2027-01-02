/**
 * @file Play a match against invented people, without a server. It sends the
 * same events, so that the screens do not notice the difference. Replace it
 * when the real connection exists.
 */

import type {
  ChatLine,
  EnemyRole,
  LobbyView,
  Phase,
  PlayerView,
  RevealedEnemy,
  RevealedTopic,
  Room,
  Secrets,
  ServerEvent,
  Station,
  Tally,
  Tile,
  Vote,
} from '../protocol.ts';
import {applyEvent} from '../services/apply_event.ts';
import {EMPTY_STATE} from '../services/game.ts';
import type {Game, GameState} from '../services/game.ts';
import {
  FIRST_ROUND_WITH_ELIMINATIONS,
  MAX_PLAYERS_TO_REPAIR_ALONE,
  MIN_PLAYERS,
  REPAIR_ALONE_MS,
  REPAIR_MS,
  describeMatch,
  getRepairStep,
} from '../services/match.ts';
import {findPath, getZone} from '../services/station_map.ts';
import {
  BLUE,
  CAST,
  GREEN,
  ORANGE,
  OWN,
  PINK,
  PURPLE,
  ROOMS,
  SMALL_TALK,
} from './cast.ts';
import {createAnswers, createLobby, createView, openScene} from './scenes.ts';
import type {SceneName} from './scenes.ts';

const TICK_MS = 200;
const STEP_MS = 280;
const SECOND_MS = 1000;
const ARRIVAL_MS = 900;
const ANSWER_MS = 1800;
const MEETING_DELAY_MS = 1500;
const WALK_CHANCE = 0.03;
const IMPOSTOR_CHANCE = 0.25;
const INVITATION_CHANCE = 0.01;
const LOST_BY_SABOTAGE = 1;
const VOTES_OF_OTHERS = 3;
const CODE = /^[A-Z0-9]{4}$/;

/** Follow the durations of backend/src/config/rules.py. */
const DURATIONS_S = {
  map: 75,
  topic: 20,
  meeting: 90,
  vote: 20,
  result: 15,
  reveal: 0,
};
const NEXT: Readonly<Record<Phase, Phase>> = {
  map: 'topic',
  topic: 'meeting',
  meeting: 'vote',
  vote: 'result',
  result: 'map',
  reveal: 'reveal',
};
/** Give these topics in each round, to the group and to the impostor. */
const TOPICS = [
  {group: 'late_to_wedding', impostor: 'forget_birthday'},
  {group: 'burnt_rice', impostor: 'burnt_rice'},
  {group: 'ten_cats', impostor: 'talk_to_plants'},
  {group: 'asleep_in_class', impostor: 'asleep_at_movies'},
  {group: 'detective', impostor: 'detective'},
] as const;
/** Set the repairs of a match, by its rounds. */
const REPAIRS_GOALS: Readonly<Record<number, number>> = {3: 4, 5: 6};
/** Accuse these characters in each round. */
const ACCUSED: ReadonlyArray<Readonly<Record<EnemyRole, string | null>>> = [
  {impostor: null, ai: GREEN},
  {impostor: GREEN, ai: BLUE},
  {impostor: null, ai: null},
  {impostor: ORANGE, ai: null},
  {impostor: null, ai: null},
];

type WithoutHeader<T> = T extends unknown ? Omit<T, 'v' | 'gen' | 'n'> : never;
type EventBody = WithoutHeader<ServerEvent>;

/** Hold a walk of the simulation. */
interface Walk {
  readonly path: ReadonlyArray<Tile>;
  readonly startedAt: number;
}

/** Pretend to be the server. */
export class SimulatedGame implements Game {
  private state: GameState;
  private readonly station: Station;
  private readonly listeners = new Set<() => void>();
  private readonly timers = new Set<ReturnType<typeof setTimeout>>();
  private walks = new Map<string, Walk>();
  private enemies: RevealedEnemy[] = [];
  private vote: Pick<Vote, 'impostor' | 'ai'> = {impostor: null, ai: null};
  private events = 0;
  private answers = 0;
  private pastTopics: RevealedTopic[] = [];

  /**
   * Create the game.
   * @param station The station, which does come from the server.
   * @param scene Screen to show without playing, or null to play.
   */
  constructor(station: Station, scene: SceneName | null = null) {
    this.station = station;
    this.state = scene
      ? openScene(scene, station)
      : {...EMPTY_STATE, isSimulated: true, station};
    this.placeEverybody();
  }

  readonly getState: Game['getState'] = () => this.state;

  readonly subscribe: Game['subscribe'] = (listener) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  readonly createRoom: Game['createRoom'] = (name, _language, options) => {
    const seats = createLobby()
      .seats.slice(0, 1)
      .map((seat) => ({...seat, name, is_ready: options.ais === 0}));
    this.change({problem: null, inviteToken: 'simulated-room'});
    this.showLobby({options, seats, can_start: false});
    this.receivePeople();
  };

  readonly joinRoom: Game['joinRoom'] = (name, _language, key) => {
    if (!CODE.test(key) && key !== 'simulated-room') {
      this.change({problem: {code: 'room_not_found', quota: null}});
      return;
    }
    const names = CAST.map((actor) => actor.name);
    if (names.includes(name)) {
      this.change({problem: {code: 'name_taken', quota: null}});
      return;
    }
    const [host, own] = createLobby().seats;
    if (!host || !own) return;
    this.change({problem: null});
    this.showLobby({
      seats: [host, {...own, name, is_ready: false}],
      own_seat: 1,
      can_start: false,
    });
    this.receivePeople();
  };

  readonly changeOptions: Game['changeOptions'] = (options) => {
    const {lobby} = this.state;
    if (!lobby) return;
    const seats = lobby.seats.map((seat, i) => ({
      ...seat,
      is_ready: options.ais === 0 || i !== lobby.own_seat || seat.is_ready,
    }));
    this.change({problem: null});
    this.showLobby({options, seats});
  };

  readonly sendInterview: Game['sendInterview'] = () => {
    const {lobby} = this.state;
    if (!lobby) return;
    this.showLobby({
      seats: lobby.seats.map((seat, i) =>
        i === lobby.own_seat ? {...seat, is_ready: true} : seat,
      ),
    });
    // Start when this player is not the host, who would press the button.
    if (lobby.own_seat > 0) this.wait(ANSWER_MS * 2, this.start);
  };

  readonly start: Game['start'] = () => {
    const {lobby} = this.state;
    if (!lobby) return;
    if (lobby.seats.length < MIN_PLAYERS) {
      this.wait(ARRIVAL_MS, this.start);
      return;
    }
    this.stopTimers();
    this.change({problem: null, match: null});
    this.openMatch(lobby);
    this.wait(TICK_MS, this.tick);
  };

  readonly leave: Game['leave'] = () => {
    this.stopTimers();
    this.change({
      lobby: null,
      match: null,
      problem: null,
      inviteToken: null,
      link: 'open',
    });
  };

  readonly reconnect: Game['reconnect'] = () => this.change({link: 'open'});

  readonly dismissProblem: Game['dismissProblem'] = () =>
    this.change({problem: null, wasClosed: false});

  readonly closeMatch: Game['closeMatch'] = () => {
    this.stopTimers();
    this.change({match: null});
  };

  readonly act: Game['act'] = (action) => {
    if (action.type === 'stay') this.emit({type: 'closing', left_ms: null});
    const view = this.getView();
    if (!view) return;
    switch (action.type) {
      case 'move':
        this.walk(OWN, action.to);
        break;
      case 'talk':
        this.talk(view, action.text);
        break;
      case 'repair':
        this.repair(view);
        break;
      case 'sabotage':
        this.spendAction(view);
        this.emitRepairs(
          'sabotage',
          Math.max(0, view.repairs - LOST_BY_SABOTAGE),
        );
        break;
      case 'eliminate':
        this.eliminate(view, action.target);
        break;
      case 'request_meeting':
        this.wait(MEETING_DELAY_MS, () => {
          if (this.getView()?.phase === 'map') this.startPhase('topic');
        });
        break;
      case 'answer_topic':
        this.changeOwn({topic_answer: action.named});
        break;
      case 'vote':
        this.vote = action;
        break;
      case 'predict':
        this.notePrediction(action.accused);
        break;
      default:
        break;
    }
  };

  /**
   * Get what the player sees now.
   * @return The view, or null without a match.
   */
  private getView(): PlayerView | null {
    return this.state.match?.view ?? null;
  }

  /**
   * Change the state and tell the screens.
   * @param change What is different.
   */
  private change(change: Partial<GameState>): void {
    this.state = {...this.state, ...change};
    for (const listener of this.listeners) listener();
  }

  /**
   * Send an event as the server would.
   * @param body The event, without its header.
   */
  private emit(body: EventBody): void {
    const event = {v: 1, gen: 1, n: ++this.events, ...body} as ServerEvent;
    this.change(applyEvent(this.state, event, Date.now()));
  }

  /**
   * Do something later, unless the player leaves before.
   * @param delay Time in milliseconds.
   * @param task What to do.
   */
  private wait(delay: number, task: () => void): void {
    const timer = setTimeout(() => {
      this.timers.delete(timer);
      task();
    }, delay);
    this.timers.add(timer);
  }

  /** Forget everything that was going to happen. */
  private stopTimers(): void {
    for (const timer of this.timers) clearTimeout(timer);
    this.timers.clear();
  }

  /**
   * Change the waiting room and send it.
   * @param change What is different.
   */
  private showLobby(change: Partial<LobbyView>): void {
    const lobby = {...(this.state.lobby ?? createLobby()), ...change};
    const isEverybodyReady = lobby.seats.every((seat) => seat.is_ready);
    const canStart = isEverybodyReady && lobby.seats.length >= MIN_PLAYERS;
    this.emit({type: 'lobby', lobby: {...lobby, can_start: canStart}});
  }

  /** Add an invented player, and then another one, until the room is full. */
  private receivePeople(): void {
    this.wait(ARRIVAL_MS, () => {
      const {lobby} = this.state;
      const seat = createLobby().seats[lobby?.seats.length ?? 0];
      if (!lobby || !seat) return;
      this.showLobby({seats: [...lobby.seats, seat]});
      this.receivePeople();
    });
  }

  /**
   * Choose the roles and send the first view.
   * @param lobby The waiting room.
   */
  private openMatch(lobby: LobbyView): void {
    const {enemies, rounds} = describeMatch(
      lobby.seats.length,
      lobby.options.ais,
    );
    const isImpostor =
      enemies.includes('impostor') && Math.random() < IMPOSTOR_CHANCE;
    const own: Partial<Secrets> = {
      lives: lobby.options.lives,
      ...(isImpostor ? {role: 'impostor', can_act: true, impostor: OWN} : {}),
    };
    const human = lobby.seats.length > MIN_PLAYERS ? ORANGE : GREEN;
    this.enemies = enemies.map((role) => {
      const impostor = isImpostor ? OWN : human;
      return {
        character: role === 'ai' ? BLUE : impostor,
        role,
        has_won: true,
        replaced_round: role === 'ai' ? 1 : null,
        expelled_round: null,
        lines: [],
      };
    });
    this.pastTopics = [];
    this.placeEverybody();
    const characters = lobby.seats.flatMap(({name, color}, i) => {
      // Give the first character to this player, wherever they sit.
      let id = CAST[i]?.id;
      if (i === lobby.own_seat) id = OWN;
      else if (i < lobby.own_seat) id = PINK;
      return id ? [{id, name, color, status: 'in_play' as const}] : [];
    });
    const view = createView(DURATIONS_S.map, own, {
      round: 1,
      rounds,
      repairs: 0,
      repairs_goal: REPAIRS_GOALS[rounds] ?? 0,
      other_topics: this.hasImpostor()
        ? TOPICS.slice(0, rounds).filter((t) => t.group !== t.impostor).length
        : 0,
      votes: enemies,
      characters,
      positions: this.listVisible(Date.now()),
    });
    this.emit({type: 'view', view});
  }

  /**
   * Tell whether the match started with an impostor.
   * @return Whether it did.
   */
  private hasImpostor(): boolean {
    return this.enemies.some(({role}) => role === 'impostor');
  }

  /** Put every character on its first tile. */
  private placeEverybody(): void {
    this.walks = new Map(
      CAST.map(({id, tile}) => [id, {path: [tile], startedAt: 0}]),
    );
  }

  /**
   * Find the real tile of a character, which the player may not see.
   * @param id Identifier of the character.
   * @param now Current time, in milliseconds.
   * @return The tile.
   */
  private locate(id: string, now: number): Tile {
    const walk = this.walks.get(id);
    const step = Math.floor((now - (walk?.startedAt ?? 0)) / STEP_MS);
    const path = walk?.path ?? [];
    return path[Math.min(step, path.length - 1)] ?? {x: 8, y: 7};
  }

  /**
   * List the characters in the same zone as the player.
   * @param now Current time, in milliseconds.
   * @return Their places.
   */
  private listVisible(now: number): PlayerView['positions'] {
    const zone = getZone(this.station, this.locate(OWN, now));
    return [...this.walks.keys()]
      .map((id) => ({character: id, tile: this.locate(id, now)}))
      .filter(({tile}) => getZone(this.station, tile) === zone);
  }

  /**
   * Walk to a tile, and tell the player only if they can see it.
   * @param id Identifier of the character.
   * @param to Destination.
   */
  private walk(id: string, to: Tile): void {
    const now = Date.now();
    const path = findPath(this.station, this.locate(id, now), to);
    this.walks.set(id, {path, startedAt: now});
    const repairing = this.getView()?.room_repair?.characters ?? [];
    if (path.length > 1 && repairing.includes(id)) this.stopRepair();
    const isVisible = this.getView()?.positions.some(
      ({character}) => character === id,
    );
    if (!isVisible) return;
    this.emit({
      type: 'walked',
      character: id,
      path,
      started_at_ms: now,
      step_ms: STEP_MS,
    });
  }

  /** Show who comes into the zone of the player and hide who leaves it. */
  private updateVisible(): void {
    const view = this.getView();
    if (!view) return;
    const now = Date.now();
    const before = view.positions.map(({character}) => character);
    const visible = this.listVisible(now);
    for (const id of before) {
      if (!visible.some(({character}) => character === id)) {
        this.emit({type: 'vanished', character: id});
      }
    }
    for (const position of visible) {
      if (before.includes(position.character)) continue;
      this.emit({type: 'appeared', position});
      const walk = this.walks.get(position.character);
      if (!walk) continue;
      this.emit({
        type: 'walked',
        character: position.character,
        path: walk.path,
        started_at_ms: walk.startedAt,
        step_ms: STEP_MS,
      });
    }
  }

  /** Move the match forward. */
  private readonly tick = () => {
    const view = this.getView();
    if (!view || this.state.match?.ending) return;
    if (view.phase === 'map') {
      for (const {id, status} of view.characters) {
        const isBusy = view.room_repair?.characters.includes(id) ?? false;
        const canWalk = id !== OWN && status === 'in_play' && !isBusy;
        if (canWalk && Math.random() < WALK_CHANCE) {
          this.walk(id, this.station.stops[this.pickRoom()]);
        }
      }
      this.updateVisible();
      this.inviteToRepair(view);
    }
    if (Date.now() >= view.phase_ends_at_ms) this.finishPhase(view);
    this.wait(TICK_MS, this.tick);
  };

  /**
   * Pick any room.
   * @return The room.
   */
  private pickRoom(): Room {
    return ROOMS[Math.floor(Math.random() * ROOMS.length)] ?? 'kitchen';
  }

  /**
   * Go from a phase to the next one, or end the match.
   * @param view What the player sees.
   */
  private finishPhase(view: PlayerView): void {
    if (view.phase === 'vote') this.countVotes(view);
    if (view.phase === 'topic') this.notePastTopic(view);
    if (view.phase === 'result') {
      const isOver = view.votes.length === 0 || view.round >= view.rounds;
      if (isOver) {
        this.endMatch(view);
        return;
      }
    }
    this.startPhase(NEXT[view.phase]);
  }

  /**
   * Start a phase.
   * @param phase The phase.
   */
  private startPhase(phase: Phase): void {
    const view = this.getView();
    if (!view) return;
    const isNewRound = phase === 'map';
    this.emit({
      type: 'phase',
      phase,
      round: view.round + (isNewRound ? 1 : 0),
      ends_at_ms: Date.now() + DURATIONS_S[phase] * SECOND_MS,
    });
    if (phase === 'vote') this.vote = {impostor: null, ai: null};
    if (phase === 'topic') {
      this.stopRepair();
      this.askTopic();
    }
    if (phase === 'meeting') {
      this.showAnswers();
      this.answer(null);
    }
    if (isNewRound) {
      this.changeOwn({topic: null, has_other_topic: false, topic_answer: null});
    }
    if (isNewRound && view.own.role === 'impostor') {
      this.changeOwn({can_act: view.own.standing === 'playing'});
    }
  }

  /** Ask the topic of the round. */
  private askTopic(): void {
    const view = this.getView();
    const topic = TOPICS[(view?.round ?? 1) - 1];
    if (!view || !topic) return;
    const isImpostor = view.own.role === 'impostor';
    this.changeOwn({
      topic: isImpostor ? topic.impostor : topic.group,
      has_other_topic: isImpostor && topic.impostor !== topic.group,
    });
  }

  /** Show whom everybody named. */
  private showAnswers(): void {
    const view = this.getView();
    if (!view) return;
    const people = view.characters.filter(({status}) => status === 'in_play');
    const answers = createAnswers(people.map(({id}) => id)).map((answer) =>
      answer.character === OWN
        ? {...answer, named: view.own.topic_answer}
        : answer,
    );
    this.emit({type: 'answers', answers});
  }

  /**
   * Keep the topic of a round to reveal it at the end.
   * @param view What the player sees.
   */
  private notePastTopic(view: PlayerView): void {
    const topic = TOPICS[view.round - 1];
    if (!topic) return;
    const isInPlay = view.votes.includes('impostor');
    const isOwn = view.own.role === 'impostor';
    this.pastTopics.push({
      round: view.round,
      group: topic.group,
      impostor: isInPlay ? topic.impostor : null,
      named: isInPlay && isOwn ? view.own.topic_answer : PURPLE,
    });
  }

  /**
   * Change what only the player knows.
   * @param change What is different.
   */
  private changeOwn(change: Partial<Secrets>): void {
    const view = this.getView();
    if (view) this.emit({type: 'own', own: {...view.own, ...change}});
  }

  /**
   * Count the votes that the script says, and the one of the player.
   * @param view What the player sees.
   */
  private countVotes(view: PlayerView): void {
    let lives = view.own.lives;
    const count = (role: EnemyRole): Tally | null => {
      if (!view.votes.includes(role)) return null;
      const script = ACCUSED[view.round - 1]?.[role] ?? null;
      const isInPlay = view.characters.some(
        ({id, status}) => id === script && status === 'in_play',
      );
      const accused = isInPlay ? script : null;
      const own = this.vote[role];
      const votes: Record<string, number> = {};
      if (accused) votes[accused] = VOTES_OF_OTHERS;
      if (own) votes[own] = (votes[own] ?? 0) + 1;
      const isRight = this.enemies.some(
        (enemy) => enemy.role === role && enemy.character === accused,
      );
      if (accused && !isRight && own === accused) lives -= 1;
      if (accused && isRight) this.expel(role, view.round);
      return {
        votes,
        nobody: own ? 1 : 2,
        accused,
        is_right: accused ? isRight : null,
      };
    };
    const tallies = {impostor: count('impostor'), ai: count('ai')};
    const left = view.votes.filter((role) => !tallies[role]?.is_right);
    const current = this.getView();
    if (current && left.length < view.votes.length) {
      // Send a whole view, like the server: no event carries these votes.
      const now = Date.now();
      this.emit({type: 'view', view: {...current, votes: left, now_ms: now}});
    }
    this.emit({type: 'votes', ...tallies});
    if (lives < view.own.lives) {
      this.changeOwn({lives: Math.max(0, lives), can_vote: lives > 0});
    }
  }

  /**
   * Take an enemy out of the match.
   * @param role What it was.
   * @param round Current round.
   */
  private expel(role: EnemyRole, round: number): void {
    this.enemies = this.enemies.map((enemy) =>
      enemy.role === role
        ? {...enemy, has_won: false, expelled_round: round}
        : enemy,
    );
    const character = this.enemies.find((enemy) => enemy.role === role);
    // Leave the character of the AI in play: the real person comes back.
    if (role === 'impostor' && character) {
      this.emit({
        type: 'status',
        character: character.character,
        status: 'expelled',
      });
    }
  }

  /**
   * Reveal the enemies.
   * @param view What the player sees.
   */
  private endMatch(view: PlayerView): void {
    const lines = view.chat.filter(({character}) => character === BLUE);
    this.emit({
      type: 'ended',
      crew_has_won: this.enemies.every((enemy) => !enemy.has_won),
      enemies: this.enemies.map((enemy) =>
        enemy.role === 'ai' ? {...enemy, lines} : enemy,
      ),
      topics: this.pastTopics,
    });
  }

  /**
   * Say something, and let somebody answer.
   * @param view What the player sees.
   * @param text What the player says.
   */
  private talk(view: PlayerView, text: string): void {
    const now = Date.now();
    const room =
      view.phase === 'map'
        ? getZone(this.station, this.locate(OWN, now))
        : null;
    this.speak(OWN, text, room);
    this.answer(room);
  }

  /**
   * Add a line to the chat.
   * @param character Who says it.
   * @param text What it says.
   * @param room Where, or null in a meeting.
   */
  private speak(character: string, text: string, room: ChatLine['room']): void {
    const line = {character, text, room, said_at_ms: Date.now()};
    this.emit({type: 'spoke', line});
  }

  /**
   * Let one of the others speak after a moment.
   * @param room Where, or null in a meeting.
   */
  private answer(room: ChatLine['room']): void {
    this.wait(ANSWER_MS, () => {
      const view = this.getView();
      if (!view || (view.phase === 'map') === (room === null)) return;
      const near = this.listVisible(Date.now()).map((p) => p.character);
      const people = view.characters.filter(
        ({id, status}) =>
          id !== OWN &&
          status === 'in_play' &&
          (room === null || near.includes(id)),
      );
      const speaker = people[this.answers % people.length];
      const text = SMALL_TALK[this.answers % SMALL_TALK.length];
      this.answers += 1;
      if (speaker && text) this.speak(speaker.id, text, room);
    });
  }

  /**
   * Ask for help to repair, or help whoever asked for it.
   * @param view What the player sees.
   */
  private repair(view: PlayerView): void {
    const {match} = this.state;
    if (!match) return;
    const step = getRepairStep(match);
    const [asking] = view.room_repair?.characters ?? [];
    if (step === 'help' && asking) this.startRepair([asking, OWN]);
    if (step !== 'ask') return;
    const now = Date.now();
    this.walk(OWN, this.locate(OWN, now));
    const inPlay = view.characters.filter(({status}) => status === 'in_play');
    if (inPlay.length <= MAX_PLAYERS_TO_REPAIR_ALONE) {
      this.startRepair([OWN]);
      return;
    }
    this.showRepair([OWN], null);
    this.waitForHelp();
  }

  /** Let somebody who is in the room help the player after a moment. */
  private waitForHelp(): void {
    this.wait(ANSWER_MS, () => {
      const {match} = this.state;
      if (!match || getRepairStep(match) !== 'wait') return;
      const helper = this.listVisible(Date.now()).find(
        ({character}) => character !== OWN,
      );
      if (helper) this.startRepair([OWN, helper.character]);
      else this.waitForHelp();
    });
  }

  /**
   * Let somebody in the room ask the player for help, now and then.
   * @param view What the player sees.
   */
  private inviteToRepair(view: PlayerView): void {
    const zone = getZone(this.station, this.locate(OWN, Date.now()));
    const canRepair =
      zone !== 'hallway' &&
      !view.room_repair &&
      !view.repaired_rooms.includes(zone) &&
      view.repairs < view.repairs_goal;
    if (!canRepair || Math.random() >= INVITATION_CHANCE) return;
    const near = view.positions.find(({character}) => character !== OWN);
    if (near) this.showRepair([near.character], null);
  }

  /**
   * Repair the room, unless somebody moves.
   * @param characters Who repairs.
   */
  private startRepair(characters: ReadonlyArray<string>): void {
    const duration = characters.length > 1 ? REPAIR_MS : REPAIR_ALONE_MS;
    const endsAt = Date.now() + duration;
    this.showRepair(characters, endsAt);
    this.wait(duration, () => {
      const view = this.getView();
      if (view?.room_repair?.ends_at_ms !== endsAt) return;
      this.showRepair([], null);
      this.emitRepairs('repair', view.repairs + 1);
    });
  }

  /** Forget the repair of this room. */
  private stopRepair(): void {
    if (this.getView()?.room_repair) this.showRepair([], null);
  }

  /**
   * Tell who repairs or asks for help.
   * @param characters Who they are. Without them there is no repair.
   * @param endsAt When it ends, or null while somebody waits for help.
   */
  private showRepair(
    characters: ReadonlyArray<string>,
    endsAt: number | null,
  ): void {
    this.emit({
      type: 'room_repair',
      room_repair:
        characters.length > 0 ? {characters, ends_at_ms: endsAt} : null,
    });
  }

  /**
   * Tell the new progress of the repairs.
   * @param cause What changed it.
   * @param repairs Repairs done.
   */
  private emitRepairs(cause: 'repair' | 'sabotage', repairs: number): void {
    const view = this.getView();
    const zone = getZone(this.station, this.locate(OWN, Date.now()));
    if (!view || zone === 'hallway') return;
    const isComplete = repairs >= view.repairs_goal;
    const clue = isComplete ? 'kitchen' : view.clue;
    this.emit({type: 'repairs', cause, room: zone, repairs, clue});
  }

  /**
   * Take the action of this round from the impostor.
   * @param view What the player sees.
   */
  private spendAction(view: PlayerView): void {
    if (view.own.can_act) this.changeOwn({can_act: false});
  }

  /**
   * Eliminate a character. It fails with the AI.
   * @param view What the player sees.
   * @param target Identifier of the character.
   */
  private eliminate(view: PlayerView, target: string): void {
    if (view.round < FIRST_ROUND_WITH_ELIMINATIONS) return;
    this.spendAction(view);
    const isAi = this.enemies.some(({character}) => character === target);
    if (isAi) {
      this.emit({type: 'rejected', action: null, code: 'not_allowed'});
      return;
    }
    this.walks.delete(target);
    this.emit({type: 'status', character: target, status: 'eliminated'});
    this.emit({type: 'vanished', character: target});
  }

  /**
   * Remember whom the player expects to be accused.
   * @param prediction Identifier of the character.
   */
  private notePrediction(prediction: string): void {
    const {match} = this.state;
    if (match) this.change({match: {...match, prediction}});
  }
}
