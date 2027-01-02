/**
 * @file Describe the messages between the page and the backend.
 *
 * Do not edit it: scripts/generate_types.py writes it from
 * backend/src/io/schemas.
 */

/** Explain why an action did nothing. */
export interface ActionRejected {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'rejected';
  readonly action: string | null;
  readonly code: RejectionCode;
}

export type Answer = string;

/** Answer the topic of the round. The last answer before the end counts. */
export interface AnswerTopic {
  readonly v: 1;
  readonly id: string;
  readonly type: 'answer_topic';
  readonly named: string;
}

/** Show whom each character named, all of them at the same time. */
export interface AnswersShown {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'answers';
  readonly answers: ReadonlyArray<TopicAnswer>;
}

/** Show both topics of a round to whoever sees everything. */
export interface BothTopics {
  readonly group: string;
  readonly impostor: string | null;
}

/** Show a character that came into sight. */
export interface CharacterAppeared {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'appeared';
  readonly position: Position;
}

/** Add a line to the chat. */
export interface CharacterSpoke {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'spoke';
  readonly line: ChatLine;
}

export type CharacterStatus = 'in_play' | 'eliminated' | 'expelled' | 'gone';

/** Hide a character that went out of sight. */
export interface CharacterVanished {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'vanished';
  readonly character: string;
}

/** Move a character that this player can see. */
export interface CharacterWalked {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'walked';
  readonly character: string;
  readonly path: ReadonlyArray<Tile>;
  readonly started_at_ms: number;
  readonly step_ms: number;
}

/** Show something that a character said. */
export interface ChatLine {
  readonly character: string;
  readonly text: string;
  readonly room: Zone | null;
  readonly said_at_ms: number;
}

export type ChatText = string;

export type ClientAction = Move | Talk | Repair | Sabotage | Eliminate | RequestMeeting | AnswerTopic | Vote | Predict | SetLanguage | Heartbeat | Stay;

/** Warn that a quiet room is going to close, or that it stays open. */
export interface ClosingChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'closing';
  readonly left_ms: number | null;
}

export type Color = 'yellow' | 'pink' | 'blue' | 'green' | 'orange' | 'purple' | 'red' | 'white';

/** Ask for a new room. */
export interface CreateRoomRequest {
  readonly name: PlayerName;
  readonly language: Language;
  readonly mode: Mode;
  readonly options: RoomOptions;
}

/** Eliminate the only character in the same room. */
export interface Eliminate {
  readonly v: 1;
  readonly id: string;
  readonly type: 'eliminate';
  readonly target: string;
}

/** Start the clock of a conversation, or forget it. */
export interface EncounterChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'encounter';
  readonly ends_at_ms: number | null;
}

export type EnemyRole = 'impostor' | 'ai';

/** Hold a block that nobody can cross. */
export interface Furniture {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly depth: number;
  readonly height: number;
  readonly color: string;
}

/** Tell that the process is alive. */
export interface Health {
  readonly status: 'ok';
}

/** Tell that the browser is still there. */
export interface Heartbeat {
  readonly v: 1;
  readonly id: string;
  readonly type: 'heartbeat';
}

/** Send the answers of the interview. */
export interface InterviewRequest {
  readonly answers: ReadonlyArray<Answer>;
  readonly accepts_notice: true;
}

/** Ask for a seat in a room. */
export interface JoinRoomRequest {
  readonly name: PlayerName;
  readonly language: Language;
  readonly key: string;
}

export type Language = 'es' | 'en';

/** Replace the waiting room. */
export interface LobbyChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'lobby';
  readonly lobby: LobbyView;
}

/** Show a player in the waiting room. */
export interface LobbySeat {
  readonly name: string;
  readonly color: Color;
  readonly is_host: boolean;
  readonly is_ready: boolean;
}

/** Show the waiting room. */
export interface LobbyView {
  readonly code: string;
  readonly mode: Mode;
  readonly options: RoomOptions;
  readonly allowed_ais: ReadonlyArray<number>;
  readonly seats: ReadonlyArray<LobbySeat>;
  readonly own_seat: number;
  readonly can_start: boolean;
}

/** Reveal who was who. */
export interface MatchEnded {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'ended';
  readonly crew_has_won: boolean;
  readonly enemies: ReadonlyArray<RevealedEnemy>;
  readonly topics: ReadonlyArray<RevealedTopic>;
}

export type Mode = 'group' | 'solo';

/** Tell who receives the texts, so that the players know it before playing. */
export interface ModelProvider {
  readonly name: string;
  readonly model: string;
  readonly may_train: boolean;
}

/** Walk to a tile. The server computes the path. */
export interface Move {
  readonly v: 1;
  readonly id: string;
  readonly type: 'move';
  readonly to: Tile;
}

export type Phase = 'map' | 'topic' | 'meeting' | 'vote' | 'result' | 'reveal';

/** Start a phase. */
export interface PhaseStarted {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'phase';
  readonly phase: Phase;
  readonly round: number;
  readonly ends_at_ms: number;
}

export type PlayerName = string;

/** Show the whole match as one player may see it. */
export interface PlayerView {
  readonly mode: Mode;
  readonly phase: Phase;
  readonly phase_ends_at_ms: number;
  readonly now_ms: number;
  readonly round: number;
  readonly rounds: number;
  readonly repairs: number;
  readonly repairs_goal: number;
  readonly clue: Zone | null;
  readonly repaired_rooms: ReadonlyArray<Room>;
  readonly encounter_ends_at_ms: number | null;
  readonly room_repair: RoomRepair | null;
  readonly other_topics: number;
  readonly answers: ReadonlyArray<TopicAnswer>;
  readonly votes: ReadonlyArray<EnemyRole>;
  readonly own: Secrets;
  readonly characters: ReadonlyArray<PublicCharacter>;
  readonly positions: ReadonlyArray<Position>;
  readonly chat: ReadonlyArray<ChatLine>;
}

/** Show where a character is. */
export interface Position {
  readonly character: string;
  readonly tile: Tile;
}

/** Guess, as a replaced player, whom the group will accuse. */
export interface Predict {
  readonly v: 1;
  readonly id: string;
  readonly type: 'predict';
  readonly accused: string;
}

/** Explain an error. Each browser writes it in the language of its player. */
export interface Problem {
  readonly code: ProblemCode;
  readonly quota: QuotaProblem | null;
}

export type ProblemCode = 'invalid_request' | 'no_session' | 'room_not_found' | 'room_full' | 'already_seated' | 'name_taken' | 'not_host' | 'not_ready' | 'invalid_options' | 'too_many_attempts' | 'ai_quota' | 'match_started' | 'unavailable';

/** Show what everybody knows about a character. */
export interface PublicCharacter {
  readonly id: string;
  readonly name: string;
  readonly color: Color;
  readonly status: CharacterStatus;
}

/** Tell why there are not enough calls to the model for a match. */
export interface QuotaProblem {
  readonly reason: 'day' | 'pace';
  readonly max_ais: number;
  readonly retry_at_ms: number;
}

export type RejectionCode = 'invalid_message' | 'not_allowed' | 'wrong_phase' | 'unreachable' | 'quotes_topic' | 'too_fast';

/** Ask for help to repair the room, or help whoever has asked for it. */
export interface Repair {
  readonly v: 1;
  readonly id: string;
  readonly type: 'repair';
}

/** Update the progress of the repairs. */
export interface RepairsChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'repairs';
  readonly cause: 'repair' | 'sabotage';
  readonly room: Room;
  readonly repairs: number;
  readonly clue: Zone | null;
}

/** Ask for the meeting from the hallway. */
export interface RequestMeeting {
  readonly v: 1;
  readonly id: string;
  readonly type: 'request_meeting';
}

/** Reveal an enemy. Each one wins or loses alone. */
export interface RevealedEnemy {
  readonly character: string;
  readonly role: EnemyRole;
  readonly has_won: boolean;
  readonly replaced_round: number | null;
  readonly expelled_round: number | null;
  readonly lines: ReadonlyArray<ChatLine>;
}

/** Reveal the topics of a round. */
export interface RevealedTopic {
  readonly round: number;
  readonly group: string;
  readonly impostor: string | null;
  readonly named: string | null;
}

export type Role = 'crew' | 'impostor' | 'ai';

export type Room = 'laboratory' | 'kitchen' | 'engines' | 'storage';

/** Hold what the host chooses before the match starts. */
export interface RoomOptions {
  readonly lives: number;
  readonly ais: number;
}

/** Show the repair of the room where this player is. */
export interface RoomRepair {
  readonly characters: ReadonlyArray<string>;
  readonly ends_at_ms: number | null;
}

/** Tell who repairs or asks for help where this character is. */
export interface RoomRepairChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'room_repair';
  readonly room_repair: RoomRepair | null;
}

/** Answer who created or joined a room. */
export interface RoomResponse {
  readonly invite_token: string;
  readonly lobby: LobbyView;
}

/** Sabotage the room where the impostor is. */
export interface Sabotage {
  readonly v: 1;
  readonly id: string;
  readonly type: 'sabotage';
}

/** Show what only this player knows. */
export interface Secrets {
  readonly character: string;
  readonly role: Role;
  readonly standing: Standing;
  readonly lives: number;
  readonly can_vote: boolean;
  readonly can_act: boolean;
  readonly impostor: string | null;
  readonly ais: ReadonlyArray<string>;
  readonly topic: string | null;
  readonly has_other_topic: boolean;
  readonly topic_answer: string | null;
  readonly both_topics: BothTopics | null;
}

/** Update what only this player knows, such as being replaced. */
export interface SecretsChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'own';
  readonly own: Secrets;
}

export type ServerEvent = LobbyChanged | ViewReplaced | PhaseStarted | CharacterWalked | CharacterAppeared | CharacterVanished | CharacterSpoke | EncounterChanged | RepairsChanged | RoomRepairChanged | AnswersShown | StatusChanged | SecretsChanged | VotesCounted | MatchEnded | ClosingChanged | ActionRejected;

/** Choose the language of this player only. Nobody else is told. */
export interface SetLanguage {
  readonly v: 1;
  readonly id: string;
  readonly type: 'set_language';
  readonly language: Language;
}

export type Standing = 'playing' | 'replaced' | 'eliminated' | 'expelled';

/** Hold the whole map. */
export interface Station {
  readonly width: number;
  readonly height: number;
  readonly zones: ReadonlyArray<ReadonlyArray<Zone | null>>;
  readonly walls: ReadonlyArray<Tile>;
  readonly furniture: ReadonlyArray<Furniture>;
  readonly stops: Record<Room, Tile>;
}

/** Announce that a character is not in play anymore. */
export interface StatusChanged {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'status';
  readonly character: string;
  readonly status: CharacterStatus;
}

/** Keep a quiet room open, after the notice that it is going to close. */
export interface Stay {
  readonly v: 1;
  readonly id: string;
  readonly type: 'stay';
}

/** Speak to the same room, or to everybody in a meeting. */
export interface Talk {
  readonly v: 1;
  readonly id: string;
  readonly type: 'talk';
  readonly text: ChatText;
}

/** Count one of the two votes. */
export interface Tally {
  readonly votes: Record<string, number>;
  readonly nobody: number;
  readonly accused: string | null;
  readonly is_right: boolean | null;
}

/** Hold the place of a tile. */
export interface Tile {
  readonly x: number;
  readonly y: number;
}

/** Show whom a character named, without the topic. */
export interface TopicAnswer {
  readonly character: string;
  readonly named: string | null;
}

/** Replace everything that the browser knows. */
export interface ViewReplaced {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'view';
  readonly view: PlayerView;
}

/** Accuse in secret. The last vote before the end counts. */
export interface Vote {
  readonly v: 1;
  readonly id: string;
  readonly type: 'vote';
  readonly impostor: string | null;
  readonly ai: string | null;
}

/** Show the result of the votes. The lives go apart, to each player. */
export interface VotesCounted {
  readonly v: 1;
  readonly gen: number;
  readonly n: number;
  readonly type: 'votes';
  readonly impostor: Tally | null;
  readonly ai: Tally | null;
}

export type Zone = 'laboratory' | 'kitchen' | 'engines' | 'storage' | 'hallway';
