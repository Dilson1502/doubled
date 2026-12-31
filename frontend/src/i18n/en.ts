/**
 * @file Hold every text of the page in English. The type makes sure that none
 * of them is missing.
 */

import type {ES} from './es.ts';

export const EN: typeof ES = {
  language: 'Language',
  motto: "One friend is lying. One isn't your friend.",
  connecting: 'Connecting to the station…',
  stationUnavailable: 'The station does not answer. Try again in a moment.',
  demo: 'Demo: the other players are not real.',
  scenes: 'Test screens',

  // Name what appears in many screens.
  openHelp: 'Help and settings',
  you: 'You',
  yourLives: (n, max) => `Your lives: ${n} of ${max}`,
  nobody: 'Nobody',
  ai: 'AI',
  crew: 'CREWMATE',
  impostor: 'IMPOSTOR',
  back: 'BACK',
  continue: 'CONTINUE',
  zones: {
    hallway: 'Hallway',
    laboratory: 'Lab',
    kitchen: 'Kitchen',
    engines: 'Engines',
    storage: 'Storage',
  },

  // Welcome the players.
  createRoom: 'CREATE ROOM',
  roomCode: 'Room code',
  code: 'CODE',
  join: 'JOIN',
  howToPlay: 'How to play',

  // Configure the room.
  setupTitle: 'SET UP YOUR ROOM',
  aiInGame: 'AI in the game',
  withoutAi: 'NO AI',
  withAi: 'WITH AI',
  aiHint: "It takes a player's place and writes like them.",
  livesPerPlayer: 'Lives per player',
  livesHint: 'You lose one if you voted for someone the group wrongly accused.',
  yourGame: 'Your game',
  enemies: 'Enemies',
  players: 'Players',
  rounds: 'Rounds',
  playersRange: '4 to 8',
  onlyImpostor: '1 impostor',
  onlyAi: '1 AI, no impostor',
  bothEnemies: '1 impostor and 1 AI',
  noteWithoutAi: 'With no AI there is no interview and no replacements.',
  noteWithAi:
    'With 4 players the AI plays alone, over 3 rounds. With 5 or more the ' +
    'impostor joins in.',
  save: 'SAVE',

  // Warn before asking for anything.
  noticeTitle: 'BEFORE YOU PLAY',
  noticeAi:
    'In this game, an AI may pretend to be someone in the group. Even you.',
  dataTitle: 'What happens to what you write',
  dataSent:
    'If the AI replaces you, your answers and anything written near your ' +
    'character are sent to an outside company that runs the AI model.',
  dataProvider: (name: string, model: string): string =>
    `Right now it is ${name}, with the model ${model}.`,
  dataDeleted: 'We delete the texts when the room closes.',
  dataKept: 'The provider may keep them for a few weeks.',
  dataTrained:
    'The provider may keep them and use them to train its models. We cannot ' +
    'delete them from there.',
  dataPrivate: "Don't write anything private.",
  yourName: 'Your name in the game',
  accept: 'I am 18 or older and I agree to my answers being used this way.',

  // Interview the player.
  aiIntroduction: 'I am the AI. I want to learn to write like you.',
  questions: [
    "Tell me what you did today, the way you'd write it to a friend",
    'What drives you crazy?',
    'What word or phrase do you always repeat?',
    'What opinion of yours does nobody share?',
  ],
  questionOf: (n, total) => `Question ${n} of ${total}`,
  writeAsInChat: 'Write like you do in the group chat',
  interviewHint:
    'Answer in the language you chat in with your friends. It can differ ' +
    'from the menus.',
  next: 'NEXT',

  // Wait for the others.
  lobbyTitle: 'WAITING ROOM',
  copyLink: 'Copy link',
  linkCopied: 'Copied',
  host: 'Host',
  ready: 'Ready',
  writing: 'Writing',
  change: 'Change',
  livesSummary: (n) =>
    n === 1 ? '1 life per player' : `${n} lives per player`,
  missingPlayers: (n) =>
    n === 1 ? '1 more player to start.' : `${n} more players to start.`,
  missingInterview: (name) => `${name} still has to finish the interview.`,
  missingInterviews: (n) => `${n} interviews to finish.`,
  allReady: 'You can start now.',
  start: 'START',
  onlyHostChanges: 'Only the host can change this.',
  hostStarts: (name) => `${name} starts the game when everyone is in.`,
  leaveRoom: 'Leave the room',

  // Explain that there is no AI available.
  quotaDayTitle: 'NO AI LEFT TODAY',
  quotaDay: "Today's allowance isn't enough for another game with AI.",
  quotaDayUntil: (time) => `The allowance renews at ${time}.`,
  quotaPaceTitle: 'THE AI IS BUSY',
  quotaPace:
    'Several games are running and there is no room for another one with AI.',
  quotaPaceUntil: (time) => `Try again in ${time}.`,
  quotaPaceOver: 'You can try again now.',
  nothingLost: 'Your room and interviews are still saved.',
  playWithoutAi: 'PLAY WITHOUT AI',
  waitInRoom: 'WAIT IN THE ROOM',

  // Reveal the role.
  youAre: 'You are',
  understood: 'GOT IT',
  crewGoalBoth: (rounds) =>
    `Find the impostor and the AI before round ${rounds} ends.`,
  crewGoalImpostor: (rounds) =>
    `Find the impostor before round ${rounds} ends.`,
  crewGoalAi: (rounds) => `Find the AI before round ${rounds} ends.`,
  impostorGoalBoth: (rounds) =>
    `Make it through round ${rounds} without being voted out. The AI is not ` +
    'your ally.',
  impostorGoalAlone: (rounds) =>
    `Make it through round ${rounds} without being voted out.`,
  impostorDoes: 'Human. Sabotages and eliminates.',
  aiDoes: "Takes a player's place and writes like them.",
  crewDoes: 'Repairs, chats and votes.',

  // Walk on the map.
  round: (n, total) => `ROUND ${n}/${total}`,
  repairs: 'Repairs',
  repairsDone: (n, goal) => `${n} of ${goal}`,
  mapLabel: 'Map: tap a tile or use the arrow keys to walk',
  nobodyHere: 'Nobody else here',
  aloneWith: (name) => `Alone with ${name}`,
  withTwo: (first, second) => `With ${first} and ${second}`,
  withMore: (first, second) => `With ${first}, ${second} and more`,
  talk: 'TALK',
  repair: 'REPAIR',
  repairing: (seconds) => `HOLD ${seconds}`,
  repaired: 'DONE',
  meeting: 'MEETING',
  meetingAsked: 'ASKED',
  sabotaged: (zone) => `Sabotage: ${zone}. 2 repairs lost.`,
  clueAi: (zone) => `Clue: the AI took its victim in: ${zone}.`,
  clueElimination: (zone) => `Clue: the last elimination was in: ${zone}.`,

  // Talk in a room.
  encounterOver:
    'Time is up. Nobody can talk here until someone comes in or leaves.',
  youAreAloneWith: (name) => `You're alone with ${name}`,
  message: 'Message',
  type: 'Type...',
  send: 'Send',
  leave: 'LEAVE',
  youAreImpostor: 'YOU ARE THE IMPOSTOR',
  impostorTip: 'Act like a robot and they may waste their AI vote on you.',
  sabotage: 'SABOTAGE',
  eliminate: 'ELIMINATE',
  oneAction: 'One action per round. Eliminate unlocks in round 2.',
  actionUsed: 'You already used your action in this round.',

  // Meet, vote and count.
  wasEliminated: (names) => `Eliminated: ${names}.`,
  accuse: 'Accuse or defend...',
  voteIn: (time) => `VOTE IN ${time}`,
  oneVoteTitle: 'YOUR VOTE',
  twoVotesTitle: 'TWO VOTES',
  whoIsImpostor: 'Who is the impostor?',
  whoIsAi: 'Who is the AI?',
  voteHint:
    "Someone is accused if at least half vote for them. If it wasn't them, " +
    'everyone who voted for them loses a life.',
  confirm: 'CONFIRM',
  voteSaved: 'VOTE SAVED',
  noLivesTitle: 'NO LIVES LEFT',
  cannotVote: 'You can no longer vote.',
  stillPlaying:
    'You are still in the game: walk, repair and convince the others.',
  onlyYouKnow: 'Only you know you have no lives left.',
  resultIn: (time) => `RESULT IN ${time}`,
  resultTitle: 'RESULT',
  continuesIn: (time) => `NEXT IN ${time}`,
  wasAi: (name) => `${name} was the AI`,
  wasAiNext: (name) => `The AI is out and the real ${name} is back.`,
  wasImpostor: (name) => `${name} was the impostor`,
  wasImpostorNext: (name) => `${name} is out of the game.`,
  isNotAi: (name) => `${name} is not the AI`,
  isNotImpostor: (name) => `${name} is not the impostor`,
  nobodyLeaves: 'Nobody leaves on this vote.',
  noAccusationImpostor: 'Nobody was accused of being the impostor',
  noAccusationAi: 'Nobody was accused of being the AI',
  noAccusationNext: 'There was no majority. Nobody loses a life.',
  votesOf: (n, total) => `${n} of ${total} votes`,
  lifeLost: (left) =>
    left === 0
      ? 'You lose your last life. No more votes.'
      : `You lose a life. ${left} left.`,
  livesNone: 'You have no lives left.',
  livesKept: 'You keep your lives.',
  onlyYouSee: 'Only you can see this.',

  // Watch after leaving the match.
  replacedTitle: 'THE AI TOOK YOUR PLACE',
  replacedText: 'It writes as you now. If they vote it out, you are back in.',
  eliminatedTitle: 'YOU WERE ELIMINATED',
  eliminatedText: "You won't return this game, but you can see everything.",
  expelledTitle: 'YOU WERE VOTED OUT',
  whatCharacterSees: 'What your character sees',
  whatHappens: 'What is happening on the station',
  nothingYet: 'Nobody has spoken yet.',
  asAi: (name) => `${name} (AI)`,
  predict: 'Predict: who will they accuse?',
  hits: (n) => `Correct: ${n}`,
  keepSecret: "Don't tell anyone. You can't write to the living.",

  // End the match.
  crewWins: 'THE CREW WINS',
  impostorWins: 'THE IMPOSTOR WINS',
  aiWins: 'THE AI WINS',
  bothWin: 'BOTH ENEMIES WIN',
  nobodyWins: 'NOBODY WINS',
  wasTheAi: 'WAS THE AI',
  expelledIn: (round) => `Voted out: round ${round}`,
  neverFound: 'Never found out',
  leftBefore: 'Left before the end',
  whatAiWrote: (name) => `What the AI wrote as ${name}`,
  replacedIn: (name, round) => `It replaced ${name} in round ${round}.`,
  rematch: 'REMATCH',
  share: 'SHARE',
  shared: 'COPIED',

  // Help at any moment.
  helpTitle: 'HELP AND SETTINGS',
  gameGoesOn: 'The game goes on',
  languageHint:
    'It only changes for you. Messages from others appear as they wrote them.',
  manual: 'Game manual',
  videos: 'Short videos',
  comingSoon: 'It will be here very soon.',
  sound: 'Sound',
  on: 'ON',
  off: 'OFF',
  privacy: 'What happens to my data',
  leaveGame: 'Leave the game',
  leaveForSure: 'Sure? Tap again to leave',
  backToGame: 'BACK TO GAME',
  offlineTitle: 'NO CONNECTION',
  offlineReturning: 'Getting you back to your spot.',
  offlineStill: 'Your character stays still. You have 60 seconds to return.',
  offlineSecret: 'Nobody else sees this notice.',
  retry: 'TRY AGAIN',
  elsewhereTitle: 'OPEN SOMEWHERE ELSE',
  elsewhere: 'You opened the game in another tab or on another device.',
  playHere: 'PLAY HERE',

  // Explain the codes of the server.
  problems: {
    invalid_request: 'Check the data and try again.',
    no_session: 'You no longer have a seat in a room. Join again.',
    room_not_found: 'There is no room with that code.',
    room_full: 'The room is full.',
    already_seated: 'You are already in a room.',
    name_taken: 'Someone already uses that name. Choose another one.',
    not_host: 'Only the host can do this.',
    not_ready: 'Someone is not ready yet.',
    invalid_options: 'Those options do not fit these players.',
    too_many_attempts: 'Too many attempts. Wait a moment.',
    ai_quota: 'There is no AI available now.',
    match_started: 'The game has already started.',
    unavailable: 'The server is not available. Try again in a moment.',
  },
  rejections: {
    invalid_message: 'That could not be sent.',
    not_allowed: 'You cannot do that now.',
    wrong_phase: 'It is too late for that.',
    unreachable: 'You cannot get there.',
    too_fast: 'Too fast. Wait a second.',
  },
};
