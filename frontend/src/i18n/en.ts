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
  idealGroup: (n) => `${n} players: great size`,
  smallGroup: (n) => `${n} players: small game`,
  suggestedGroup: 'It is more fun with 6 to 8.',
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
  topicWarning: (n, total) =>
    `In ${n} of ${total} rounds, the impostor gets another topic.`,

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
  help: 'HELP',
  waitingForHelp: 'WAITING',
  othersRepair: 'IN USE',
  asksForHelp: (name) => `${name} wants to repair with you`,
  takesTwo: 'It takes two people and 5 seconds.',
  waitHere: 'It takes two. Wait here until someone helps you.',
  notNow: 'NOT NOW',
  repairingWith: (name) => `Repairing with ${name}`,
  repairingAlone: 'Repairing alone',
  stayStill: 'Stay still. You can keep talking.',
  stayStillAlone: "Don't move. It is faster if someone helps.",
  meeting: 'MEETING',
  meetingAsked: 'ASKED',
  sabotaged: (zone) => `Sabotage: ${zone}. 1 repair lost.`,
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
  noActionInRepair: "You can't act during a repair.",

  // Answer the topic of the round.
  topicTitle: "THIS ROUND'S TOPIC",
  pickFriend: 'Pick a friend',
  topicOfGroup: "The topic won't show in the meeting. Don't quote it.",
  topicIsDifferent:
    "Your topic differs from the group's. Work out theirs and blend in.",
  topicIsSame: 'This round you have the same topic as the group.',
  answersTogether: 'All answers appear at the same time.',
  whoNamedWhom: 'Who named whom',
  askWhy: 'Ask why.',
  named: 'named',
  topicOfCharacter: "Your character's topic",
  aiNamed: (name) => `The AI named ${name} for you`,
  aiIsThinking: 'The AI has not answered for you yet',
  whomWouldYouName: 'Who would you name?',
  onlyYouSeeAnswer: 'Only you see your answer.',
  youSeeBothTopics: 'You can see both topics.',
  groupTopic: "Group's topic",
  impostorTopic: "Impostor's topic",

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
  seeTopics: 'SEE THE TOPICS',
  topicsTitle: 'THE TOPICS',
  roundNumber: (n) => `Round ${n}`,
  hadSameTopic: (name) => `${name} had the same topic`,
  gotTopic: (name) => `${name} got:`,
  namedSomebody: (name) => `Named ${name}`,
  namedNobody: 'Did not answer',
  share: 'SHARE',
  shared: 'COPIED',

  // Explain the game in the manual.
  manualTitle: 'MANUAL',
  manualIntroduction: 'Read it in 3 minutes or jump to what you need.',
  contents: 'Contents',
  previous: 'BACK',
  done: 'DONE',
  phases: {
    map: 'Map',
    topic: 'Topic',
    meeting: 'Meeting',
    vote: 'Votes',
    result: 'Result',
  },
  manualPages: {
    goal: {
      title: 'The goal',
      points: [
        'Most players are crewmates: they repair, chat and vote.',
        'The impostor is a friend. They sabotage and eliminate.',
        "The AI takes someone's place and writes like them.",
        'The crew wins by voting out every enemy. Any enemy still inside ' +
          'wins on their own.',
      ],
    },
    round: {
      title: 'One round',
      points: [
        'Map: walk, repair and talk to whoever is in your room.',
        "Topic: everyone answers a question with a friend's name.",
        'Meeting: you see who named whom. Ask why, accuse and defend.',
        'Votes and result: see who leaves or which accusation failed.',
        'There are 5 rounds, or 3 with a single enemy.',
      ],
    },
    topic: {
      title: 'The topic',
      points: [
        'Everyone answers in 20 seconds. The answers appear together.',
        'In 3 of 5 rounds, or 2 of 3, the impostor gets a similar but ' +
          'different topic.',
        'The meeting hides the topic, and the chat returns messages that ' +
          "copy it. Don't say it out loud.",
        'The AI answers like your friend, without their memories.',
      ],
    },
    map: {
      title: 'The map',
      points: [
        'Tap a tile and your character walks there.',
        'You only see people in the same room as you.',
        'Two people repair a room, 5 seconds without moving. With 4 or ' +
          'fewer left, one can do it in 10.',
        'At 6 repairs, or 4 in short games, the group gets a clue.',
        'Being alone is dangerous. That is when both enemies strike.',
      ],
    },
    votes: {
      title: 'Votes and lives',
      points: [
        'You vote for who is the impostor and who is the AI, while both are ' +
          'in play. You can also vote Nobody.',
        'Someone is accused if at least half vote for them.',
        'If the accusation is wrong, nobody leaves. Those who voted for that ' +
          'name lose a life.',
        "Only you see your lives. With none left you keep playing, but can't " +
          'vote.',
      ],
    },
    impostor: {
      title: 'If you are the impostor',
      points: [
        'You get one action per round: sabotage or eliminate.',
        'Sabotage undoes 1 repair and everyone learns the room.',
        'Eliminate works alone with someone, from round 2, but not ' +
          'during a repair.',
        'The game tells you if your topic is different. Work out theirs.',
        'The AI is not your ally. Try to eliminate it and you waste your ' +
          'action.',
      ],
    },
    out: {
      title: 'If you are taken out',
      points: [
        'If the AI replaces you, you see what your character sees and ' +
          'predict who gets accused.',
        'If that AI is voted out, you return with at least one life.',
        "If the impostor eliminates you, you don't return, but you see " +
          'everything.',
        "Don't tell anyone what you see.",
      ],
    },
    host: {
      title: 'Hosting a room',
      points: [
        'It is more fun with 6 to 8 players. With 4, the AI plays without an ' +
          'impostor.',
        'Choose 1 to 3 lives per player. More lives make enemies easier to ' +
          'find.',
        'Share the link or the code. Nobody has to sign up.',
        'Each player picks a language and can change it anytime.',
        'If nobody does anything for a while, the room closes. It warns 2 ' +
          'minutes before, and one tap keeps it open.',
      ],
    },
  },

  // Tell the videos, which have captions instead of a voice.
  play: 'PLAY',
  pause: 'PAUSE',
  goBack: 'Back',
  sceneOf: (n, total) => `Scene ${n} of ${total}`,
  videoTitles: {
    about: 'What is Doubled',
    repairs: 'Repair in pairs',
    topic: 'The topic',
    votes: 'Votes and lives',
    replaced: 'You were replaced',
    host: 'Create your room',
  },
  videoCaptions: {
    friends: 'A group of friends enters a station.',
    impostor: 'One is the impostor. They sabotage and eliminate.',
    alone: 'And an AI looks for whoever is left alone.',
    replaced: "It takes Nico's place and writes like Nico.",
    talk: "Talk to everyone. Who can't remember what you did together?",
    motto: "One friend is lying. One isn't your friend.",
    takesTwo: 'It takes two people to repair a room.',
    stayStill: 'Stay still until it is done. You can keep talking.',
    repairAlone: 'With few players left, one can do it, but slower.',
    repairSafe: 'While you repair, nobody can eliminate you.',
    repairClue: 'With enough repairs, the group gets a clue.',
    sabotage: 'But the impostor can sabotage and undo one.',
    nameFriend:
      "Before every meeting there is a topic. Answer with a friend's name.",
    allAtOnce: 'All answers appear together. You see who named whom.',
    otherTopic: 'Sometimes the impostor gets a similar but different topic.',
    blendIn: 'The game tells them, so they have to blend in.',
    askWhy: "Ask why, but don't say the topic.",
    aiAnswers: "The AI answers too, but without your friend's memories.",
    twoVotes: 'After every meeting you vote twice: impostor and AI.',
    half: 'If at least half vote for someone, they are accused.',
    right: 'If you are right, the enemy is out.',
    wrong: 'Wrong name? Nobody leaves. Whoever voted for it loses a life.',
    noLives: "With no lives you keep playing, but can't vote.",
    taken: 'You were alone and the AI took your place.',
    watch: 'Now it writes as you. You see what your character sees.',
    predict: 'Predict who they will accuse.',
    comeBack: 'If the AI is voted out, you are back in.',
    chooseAi: 'Create the room and choose whether an AI sneaks in.',
    chooseLives: 'Choose how many lives each player gets.',
    shareCode: 'Share the code or the link with your friends.',
    chooseLanguage:
      'Everyone plays in their own language and can switch anytime.',
    start: 'When everyone is in, start.',
  },
  videoLines: {
    askMemory: 'where did we go for my birthday?',
    forgetMemory: "lol I don't remember",
    askName: 'nico is that you?',
    pretend: 'lol who else',
    wantsHelp: 'Nico wants to repair with you',
    askWhere: 'so where were you?',
    clue: 'Clue: the AI took its victim in the kitchen.',
    // Invent both: a real pair would give away the topic of the group.
    topic: 'Who would eat cold pizza?',
    similarTopic: 'Who would have pizza for breakfast?',
    warning: "Your topic differs from the group's.",
    whyHer: 'why sofi?',
    noReason: 'uh... idk, just because lol',
    whyMe: 'why me?',
    invented: 'lol idk, it fits you',
  },

  // Help at any moment.
  helpTitle: 'HELP AND SETTINGS',
  gameGoesOn: 'The game goes on',
  languageHint:
    'It only changes for you. Messages from others appear as they wrote them.',
  manual: 'Game manual',
  videos: 'Short videos',
  mute: 'Mute',
  unmute: 'Turn the sound on',
  volume: 'Volume',
  headphones: 'I use headphones',
  headphonesHint:
    'Adds your steps, taps and room messages. Only you should hear them.',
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

  // Close a room that nobody uses.
  roomCloses: 'The room will close in',
  roomIsQuiet: 'Nobody has done anything for a while.',
  stay: 'STAY HERE',
  roomClosed: 'The room closed because nobody did anything for a while.',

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
    quotes_topic: 'That copies the topic. Use other words.',
  },
};
