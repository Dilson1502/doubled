/**
 * @file Hold every text of the page in Spanish.
 */

export const ES = {
  language: 'Idioma',
  motto: 'Un amigo te está mintiendo. Otro ya no es tu amigo.',
  connecting: 'Conectando con la estación…',
  stationUnavailable:
    'La estación no responde. Intenta de nuevo en un momento.',
  demo: 'Demostración: los demás jugadores son de prueba.',
  scenes: 'Pantallas de prueba',

  // Name what appears in many screens.
  openHelp: 'Ayuda y ajustes',
  you: 'Tú',
  yourLives: (n: number, max: number): string => `Tus vidas: ${n} de ${max}`,
  nobody: 'Nadie',
  ai: 'IA',
  crew: 'TRIPULANTE',
  impostor: 'IMPOSTOR',
  back: 'VOLVER',
  continue: 'CONTINUAR',
  zones: {
    hallway: 'Pasillo',
    laboratory: 'Laboratorio',
    kitchen: 'Cocina',
    engines: 'Motores',
    storage: 'Bodega',
  },

  // Welcome the players.
  createRoom: 'CREAR SALA',
  roomCode: 'Código de sala',
  code: 'CÓDIGO',
  join: 'ENTRAR',
  howToPlay: 'Cómo se juega',

  // Configure the room.
  setupTitle: 'CONFIGURA TU SALA',
  aiInGame: 'IA en la partida',
  withoutAi: 'SIN IA',
  withAi: 'CON IA',
  aiHint: 'Ocupa el lugar de un jugador y escribe como él.',
  livesPerPlayer: 'Vidas por jugador',
  livesHint: 'Pierdes una si votas por alguien y el grupo lo acusa por error.',
  yourGame: 'Así queda la partida',
  enemies: 'Enemigos',
  players: 'Jugadores',
  rounds: 'Rondas',
  playersRange: '4 a 8',
  onlyImpostor: '1 impostor',
  onlyAi: '1 IA, sin impostor',
  bothEnemies: '1 impostor y 1 IA',
  noteWithoutAi: 'Sin IA no hay entrevista ni reemplazos.',
  noteWithAi:
    'Con 4 jugadores va la IA sola, en 3 rondas. Con 5 o más se suma el ' +
    'impostor.',
  save: 'GUARDAR',

  // Warn before asking for anything.
  noticeTitle: 'ANTES DE JUGAR',
  noticeAi:
    'En esta partida, una IA puede hacerse pasar por alguien del grupo. ' +
    'También por ti.',
  dataTitle: 'Qué pasa con lo que escribes',
  dataSent:
    'Si la IA te reemplaza, tus respuestas y lo que se escriba cerca de tu ' +
    'personaje se envían a una empresa externa que da el modelo de IA.',
  dataProvider: (name: string, model: string): string =>
    `Hoy es ${name}, con el modelo ${model}.`,
  dataDeleted: 'Nosotros borramos los textos al cerrar la sala.',
  dataKept: 'El proveedor puede conservarlos unas semanas.',
  dataTrained:
    'El proveedor puede guardarlos y usarlos para entrenar sus modelos. ' +
    'No podemos borrarlos de allí.',
  dataPrivate: 'No escribas nada privado.',
  yourName: 'Tu nombre en el juego',
  accept: 'Tengo 18 años o más y acepto que mis respuestas se usen así.',

  // Interview the player.
  aiIntroduction: 'Soy la IA. Quiero aprender a escribir como tú.',
  questions: [
    'Cuéntame qué hiciste hoy, como se lo escribirías a un amigo',
    '¿Qué te saca de quicio?',
    '¿Qué palabra o frase repites siempre?',
    '¿Qué opinión tuya nadie comparte?',
  ],
  questionOf: (n: number, total: number): string => `Pregunta ${n} de ${total}`,
  writeAsInChat: 'Escribe como en el chat del grupo',
  interviewHint:
    'Responde en el idioma en que chateas con tus amigos. No tiene que ser ' +
    'el de los menús.',
  next: 'SIGUIENTE',

  // Wait for the others.
  lobbyTitle: 'SALA DE ESPERA',
  copyLink: 'Copiar link',
  linkCopied: 'Copiado',
  host: 'Creó la sala',
  ready: 'Ya está',
  writing: 'Escribiendo',
  change: 'Cambiar',
  livesSummary: (n: number): string =>
    n === 1 ? '1 vida por jugador' : `${n} vidas por jugador`,
  missingPlayers: (n: number): string =>
    n === 1 ? 'Falta 1 jugador para empezar.' : `Faltan ${n} jugadores.`,
  missingInterview: (name: string): string =>
    `Falta que ${name} termine la entrevista.`,
  missingInterviews: (n: number): string => `Faltan ${n} entrevistas.`,
  allReady: 'Ya pueden empezar.',
  idealGroup: (n: number): string => `${n} jugadores: partida ideal`,
  smallGroup: (n: number): string => `${n} jugadores: partida pequeña`,
  suggestedGroup: 'Se disfruta más con 6 a 8.',
  start: 'EMPEZAR',
  onlyHostChanges: 'Solo quien creó la sala puede cambiar esto.',
  hostStarts: (name: string): string =>
    `${name} empieza la partida cuando estén todos.`,
  leaveRoom: 'Salir de la sala',

  // Explain that there is no AI available.
  quotaDayTitle: 'HOY YA NO QUEDA IA',
  quotaDay: 'El cupo de hoy no alcanza para otra partida con IA.',
  quotaDayUntil: (time: string): string => `A las ${time} se renueva el cupo.`,
  quotaPaceTitle: 'LA IA ESTÁ OCUPADA',
  quotaPace: 'Hay varias partidas a la vez y ahora no cabe otra con IA.',
  quotaPaceUntil: (time: string): string => `Prueba otra vez en ${time}.`,
  quotaPaceOver: 'Ya puedes probar otra vez.',
  nothingLost: 'Tu sala y las entrevistas siguen guardadas.',
  playWithoutAi: 'JUGAR SIN IA',
  waitInRoom: 'ESPERAR EN LA SALA',

  // Reveal the role.
  youAre: 'Eres',
  understood: 'ENTENDIDO',
  crewGoalBoth: (rounds: number): string =>
    `Descubre al impostor y a la IA antes de que acabe la ronda ${rounds}.`,
  crewGoalImpostor: (rounds: number): string =>
    `Descubre al impostor antes de que acabe la ronda ${rounds}.`,
  crewGoalAi: (rounds: number): string =>
    `Descubre a la IA antes de que acabe la ronda ${rounds}.`,
  impostorGoalBoth: (rounds: number): string =>
    `Llega a la ronda ${rounds} sin que te expulsen. La IA no es tu aliada.`,
  impostorGoalAlone: (rounds: number): string =>
    `Llega a la ronda ${rounds} sin que te expulsen.`,
  impostorDoes: 'Humano. Sabotea y elimina.',
  aiDoes: 'Ocupa el lugar de otro y escribe como él.',
  crewDoes: 'Repara, conversa y vota.',
  topicWarning: (n: number, total: number): string =>
    `En ${n} de ${total} rondas, el impostor recibe otro tema.`,

  // Walk on the map.
  round: (n: number, total: number): string => `RONDA ${n}/${total}`,
  repairs: 'Reparaciones',
  repairsDone: (n: number, goal: number): string => `${n} de ${goal}`,
  mapLabel: 'Mapa: toca una baldosa o usa las flechas para caminar',
  nobodyHere: 'Nadie más aquí',
  aloneWith: (name: string): string => `A solas con ${name}`,
  withTwo: (first: string, second: string): string =>
    `Con ${first} y ${second}`,
  withMore: (first: string, second: string): string =>
    `Con ${first}, ${second} y más`,
  talk: 'HABLAR',
  repair: 'REPARAR',
  repairing: (seconds: number): string => `QUIETO ${seconds}`,
  repaired: 'LISTO',
  help: 'AYUDAR',
  waitingForHelp: 'ESPERANDO',
  othersRepair: 'EN OBRA',
  asksForHelp: (name: string): string => `${name} quiere reparar contigo`,
  takesTwo: 'Hacen falta dos. Tardan 5 segundos.',
  waitHere: 'Hacen falta dos. Espera aquí a que alguien te ayude.',
  notNow: 'AHORA NO',
  repairingWith: (name: string): string => `Reparando con ${name}`,
  repairingAlone: 'Reparando a solas',
  stayStill: 'No se muevan. Pueden seguir hablando.',
  stayStillAlone: 'No te muevas. Si alguien ayuda, tardan menos.',
  meeting: 'REUNIÓN',
  meetingAsked: 'PEDIDA',
  sabotaged: (zone: string): string => `Sabotearon: ${zone}. Se pierde 1.`,
  clueAi: (zone: string): string =>
    `Pista: la IA tomó a su víctima en ${zone}.`,
  clueElimination: (zone: string): string =>
    `Pista: la última eliminación fue en ${zone}.`,

  // Talk in a room.
  encounterOver:
    'Se acabó el tiempo de hablar aquí, hasta que alguien entre o salga.',
  youAreAloneWith: (name: string): string => `Estás a solas con ${name}`,
  message: 'Mensaje',
  type: 'Escribe...',
  send: 'Enviar',
  leave: 'SALIR',
  youAreImpostor: 'ERES EL IMPOSTOR',
  impostorTip: 'Si pareces robot, quizá gasten el voto de IA en ti.',
  sabotage: 'SABOTEAR',
  eliminate: 'ELIMINAR',
  oneAction: 'Una acción por ronda. Eliminar se activa desde la ronda 2.',
  actionUsed: 'Ya usaste tu acción de esta ronda.',
  noActionInRepair: 'No puedes actuar durante una reparación.',

  // Answer the topic of the round.
  topicTitle: 'TEMA DE LA RONDA',
  pickFriend: 'Elige a un amigo',
  topicOfGroup:
    'El tema no saldrá en la reunión. No lo digas con sus palabras.',
  topicIsDifferent:
    'Tu tema es distinto al del grupo. Deduce el suyo y disimula.',
  topicIsSame: 'Esta ronda tienes el mismo tema que el grupo.',
  answersTogether: 'Las respuestas salen todas a la vez.',
  whoNamedWhom: 'Quién nombró a quién',
  askWhy: '¿Por qué?',
  named: 'nombró a',
  topicOfCharacter: 'Tema de tu personaje',
  aiNamed: (name: string): string => `La IA nombró a ${name} por ti`,
  aiIsThinking: 'La IA todavía no ha respondido por ti',
  whomWouldYouName: '¿A quién nombrarías tú?',
  onlyYouSeeAnswer: 'Tu respuesta solo la ves tú.',
  youSeeBothTopics: 'Tú sí ves los dos temas.',
  groupTopic: 'Tema del grupo',
  impostorTopic: 'Tema del impostor',

  // Meet, vote and count.
  wasEliminated: (names: string): string => `Eliminaron a ${names}.`,
  accuse: 'Acusa o defiéndete...',
  voteIn: (time: string): string => `VOTOS EN ${time}`,
  oneVoteTitle: 'TU VOTO',
  twoVotesTitle: 'DOS VOTOS',
  whoIsImpostor: '¿Quién es el impostor?',
  whoIsAi: '¿Quién es la IA?',
  voteHint:
    'Se acusa a alguien si al menos la mitad vota por su nombre. Si no era, ' +
    'quienes votaron por él pierden una vida.',
  confirm: 'CONFIRMAR',
  voteSaved: 'VOTO GUARDADO',
  noLivesTitle: 'SIN VIDAS',
  cannotVote: 'Ya no puedes votar.',
  stillPlaying: 'Sigues en la partida: camina, repara y convence a los demás.',
  onlyYouKnow: 'Solo tú sabes que no tienes vidas.',
  resultIn: (time: string): string => `RESULTADO EN ${time}`,
  resultTitle: 'RESULTADO',
  continuesIn: (time: string): string => `SIGUE EN ${time}`,
  wasAi: (name: string): string => `${name} era la IA`,
  wasAiNext: (name: string): string => `Sale la IA y vuelve ${name} de verdad.`,
  wasImpostor: (name: string): string => `${name} era el impostor`,
  wasImpostorNext: (name: string): string => `${name} sale de la partida.`,
  isNotAi: (name: string): string => `${name} no es la IA`,
  isNotImpostor: (name: string): string => `${name} no es el impostor`,
  nobodyLeaves: 'Nadie sale por este voto.',
  noAccusationImpostor: 'Nadie fue acusado de impostor',
  noAccusationAi: 'Nadie fue acusado de IA',
  noAccusationNext: 'No hubo mayoría. Nadie pierde vidas.',
  votesOf: (n: number, total: number): string => `${n} de ${total} votos`,
  lifeLost: (left: number): string =>
    left === 0
      ? 'Pierdes tu última vida. Ya no votas.'
      : `Pierdes una vida. Te ${left === 1 ? 'queda' : 'quedan'} ${left}.`,
  livesNone: 'No te quedan vidas.',
  livesKept: 'Conservas tus vidas.',
  onlyYouSee: 'Solo tú ves esto.',

  // Watch after leaving the match.
  replacedTitle: 'LA IA TOMÓ TU LUGAR',
  replacedText: 'Ahora escribe por ti. Si la expulsan, vuelves a jugar.',
  eliminatedTitle: 'TE ELIMINARON',
  eliminatedText: 'Ya no vuelves a esta partida, pero puedes verlo todo.',
  expelledTitle: 'TE EXPULSARON',
  whatCharacterSees: 'Lo que ve tu personaje',
  whatHappens: 'Lo que pasa en la estación',
  nothingYet: 'Todavía nadie ha hablado.',
  asAi: (name: string): string => `${name} (IA)`,
  predict: 'Predice: ¿a quién van a acusar?',
  hits: (n: number): string => `Aciertos: ${n}`,
  keepSecret: 'No se lo cuentes a nadie. No puedes escribirles a los vivos.',

  // End the match.
  crewWins: 'GANA LA TRIPULACIÓN',
  impostorWins: 'GANA EL IMPOSTOR',
  aiWins: 'GANA LA IA',
  bothWin: 'GANAN LOS DOS ENEMIGOS',
  nobodyWins: 'NADIE GANA',
  wasTheAi: 'ERA LA IA',
  expelledIn: (round: number): string => `Expulsión: ronda ${round}`,
  neverFound: 'Nadie lo descubrió',
  leftBefore: 'Se fue antes del final',
  whatAiWrote: (name: string): string => `Lo que la IA escribió como ${name}`,
  replacedIn: (name: string, round: number): string =>
    `Reemplazó a ${name} en la ronda ${round}.`,
  rematch: 'REVANCHA',
  seeTopics: 'VER LOS TEMAS',
  topicsTitle: 'LOS TEMAS',
  roundNumber: (n: number): string => `Ronda ${n}`,
  hadSameTopic: (name: string): string => `${name} tenía el mismo tema`,
  gotTopic: (name: string): string => `A ${name} le salió:`,
  namedSomebody: (name: string): string => `Nombró a ${name}`,
  namedNobody: 'No respondió',
  share: 'COMPARTIR',
  shared: 'COPIADO',

  // Explain the game in the manual.
  manualTitle: 'MANUAL',
  manualIntroduction: 'Léelo en 3 minutos o ve directo a lo que necesitas.',
  contents: 'Índice',
  previous: 'ANTES',
  done: 'LISTO',
  phases: {
    map: 'Mapa',
    topic: 'Tema',
    meeting: 'Reunión',
    vote: 'Votos',
    result: 'Resultado',
  },
  manualPages: {
    goal: {
      title: 'El objetivo',
      points: [
        'Casi todos son tripulantes: reparan, conversan y votan.',
        'El impostor es un amigo. Sabotea y elimina.',
        'La IA toma el lugar de alguien y escribe como esa persona.',
        'La tripulación gana si expulsa a todos los enemigos. Cada enemigo ' +
          'que siga dentro gana por su cuenta.',
      ],
    },
    round: {
      title: 'Una ronda',
      points: [
        'Mapa: camina, repara y habla con quien esté en tu sala.',
        'Tema: todos responden una pregunta con el nombre de un amigo.',
        'Reunión: se ve quién nombró a quién. Pregunten por qué, acusen y ' +
          'defiéndanse.',
        'Votos y resultado: se sabe quién sale o qué acusación falló.',
        'Son 5 rondas, o 3 si hay un solo enemigo.',
      ],
    },
    topic: {
      title: 'El tema',
      points: [
        'Todos responden en 20 segundos. Las respuestas salen a la vez.',
        'En 3 de 5 rondas, o en 2 de 3, el impostor recibe un tema ' +
          'parecido, pero distinto.',
        'La reunión no muestra el tema, y el chat devuelve los mensajes ' +
          'que lo copian. No lo digan en voz alta.',
        'La IA responde como tu amigo, pero sin sus recuerdos.',
      ],
    },
    map: {
      title: 'El mapa',
      points: [
        'Toca una baldosa y tu personaje camina hasta allí.',
        'Solo ves a quien está en tu misma sala.',
        'Reparan dos en la misma sala, 5 segundos sin moverse. Si quedan ' +
          '4 o menos, basta uno en 10.',
        'Con 6 reparaciones, o 4 si son 3 rondas, el grupo recibe una pista.',
        'Quedarte a solas es peligroso. Ahí atacan los dos enemigos.',
      ],
    },
    votes: {
      title: 'Votos y vidas',
      points: [
        'Votas quién es el impostor y quién es la IA, si los dos siguen en ' +
          'juego. También puedes votar por Nadie.',
        'Se acusa a alguien si al menos la mitad vota por su nombre.',
        'Si la acusación falla, nadie sale. Quienes votaron por ese nombre ' +
          'pierden una vida.',
        'Solo tú ves tus vidas. Sin vidas sigues jugando, pero ya no votas.',
      ],
    },
    impostor: {
      title: 'Si eres el impostor',
      points: [
        'Tienes una acción por ronda: sabotear o eliminar.',
        'Sabotear quita 1 reparación y todos saben en qué sala fue.',
        'Eliminar sirve a solas con alguien, desde la ronda 2, pero no ' +
          'mientras reparan.',
        'El juego te avisa si tu tema es distinto. Deduce el del grupo.',
        'La IA no es tu aliada. Si intentas eliminarla, gastas la acción.',
      ],
    },
    out: {
      title: 'Si te sacan del juego',
      points: [
        'Si la IA te reemplaza, ves lo que ve tu personaje y predices a ' +
          'quién van a acusar.',
        'Si expulsan a esa IA, vuelves con al menos una vida.',
        'Si el impostor te elimina, ya no vuelves, pero lo ves todo.',
        'No le cuentes a nadie lo que ves.',
      ],
    },
    host: {
      title: 'Crear una sala',
      points: [
        'Se disfruta más con 6 a 8 jugadores. Con 4, la IA juega sin ' +
          'impostor.',
        'Elige de 1 a 3 vidas por jugador. Con más vidas es más fácil ' +
          'descubrir a los enemigos.',
        'Comparte el link o el código. Nadie tiene que registrarse.',
        'Cada quien elige su idioma y lo cambia cuando quiera.',
        'Si nadie hace nada en un buen rato, la sala se cierra. Avisa 2 ' +
          'minutos antes, y basta un toque para seguir.',
      ],
    },
  },

  // Tell the videos, which have captions instead of a voice.
  play: 'VER',
  pause: 'PAUSA',
  goBack: 'Volver',
  sceneOf: (n: number, total: number): string => `Escena ${n} de ${total}`,
  videoTitles: {
    about: 'Qué es Doubled',
    repairs: 'Reparar en pareja',
    topic: 'El tema',
    votes: 'Votos y vidas',
    replaced: 'Te reemplazaron',
    host: 'Crea tu sala',
  },
  videoCaptions: {
    friends: 'Un grupo de amigos entra a una estación.',
    impostor: 'Uno es el impostor. Sabotea y elimina.',
    alone: 'Y una IA busca a quien se quede solo.',
    replaced: 'Toma su lugar y escribe como él.',
    talk: 'Habla con todos. ¿Quién no recuerda lo que vivieron juntos?',
    motto: 'Un amigo te está mintiendo. Otro ya no es tu amigo.',
    takesTwo: 'Para reparar una sala hacen falta dos.',
    stayStill: 'No se muevan hasta terminar. Pueden seguir hablando.',
    repairAlone: 'Si quedan pocos, uno solo puede, pero tarda más.',
    repairSafe: 'Mientras reparas, nadie puede eliminarte.',
    repairClue: 'Con suficientes reparaciones, el grupo recibe una pista.',
    sabotage: 'Pero el impostor puede sabotear y quitar una.',
    nameFriend:
      'Antes de cada reunión hay un tema. Respondes con el nombre de un amigo.',
    allAtOnce: 'Las respuestas salen a la vez. Se ve quién nombró a quién.',
    otherTopic: 'A veces, el impostor recibe un tema parecido, pero distinto.',
    blendIn: 'El juego le avisa, y tendrá que disimular.',
    askWhy: 'Pregunten por qué, pero no digan el tema.',
    aiAnswers: 'La IA también responde, pero sin los recuerdos de tu amigo.',
    twoVotes: 'Tras cada reunión votas dos veces: impostor e IA.',
    half: 'Si al menos la mitad vota por alguien, lo acusan.',
    right: 'Si aciertan, el enemigo sale.',
    wrong: 'Si fallan, nadie sale. Quien votó por ese nombre pierde una vida.',
    noLives: 'Sin vidas sigues jugando, pero ya no votas.',
    taken: 'Te quedaste solo y la IA tomó tu lugar.',
    watch: 'Ahora ella escribe por ti. Tú ves lo que ve tu personaje.',
    predict: 'Predice a quién van a acusar.',
    comeBack: 'Si expulsan a la IA, vuelves a jugar.',
    chooseAi: 'Crea la sala y elige si habrá una IA infiltrada.',
    chooseLives: 'Elige cuántas vidas tendrá cada jugador.',
    shareCode: 'Comparte el código o el link con tus amigos.',
    chooseLanguage: 'Cada quien juega en su idioma y lo cambia cuando quiera.',
    start: 'Cuando estén todos, empieza.',
  },
  videoLines: {
    askMemory: 'y a dónde fuimos en mi cumple?',
    forgetMemory: 'uy ni me acuerdo jaja',
    askName: 'nico eres tú?',
    pretend: 'obvio jaja quién más',
    wantsHelp: 'Nico quiere reparar contigo',
    askWhere: 'y tú dónde estabas?',
    clue: 'Pista: la IA tomó a su víctima en la cocina.',
    // Invent both: a real pair would give away the topic of the group.
    topic: '¿Quién comería pizza fría?',
    similarTopic: '¿Quién desayunaría pizza?',
    warning: 'Tu tema es distinto al del grupo.',
    whyHer: 'por qué a sofi?',
    noReason: 'eh... no sé, porque sí jaja',
    whyMe: 'por qué a mí?',
    invented: 'jaja no sé, te pega',
  },

  // Help at any moment.
  helpTitle: 'AYUDA Y AJUSTES',
  gameGoesOn: 'La partida sigue',
  languageHint:
    'Solo cambia para ti. Los mensajes de los demás se ven como los ' +
    'escribieron.',
  manual: 'Manual del juego',
  videos: 'Videos cortos',
  mute: 'Silenciar',
  unmute: 'Activar el sonido',
  volume: 'Volumen',
  headphones: 'Uso audífonos',
  headphonesHint:
    'Agrega tus pasos, toques y mensajes de sala. Solo tú debes oírlos.',
  on: 'SÍ',
  off: 'NO',
  privacy: 'Qué pasa con mis datos',
  leaveGame: 'Salir de la partida',
  leaveForSure: '¿Seguro? Toca otra vez para salir',
  backToGame: 'VOLVER AL JUEGO',
  offlineTitle: 'SIN CONEXIÓN',
  offlineReturning: 'Estamos volviendo a tu lugar.',
  offlineStill: 'Tu personaje se queda quieto. Tienes 60 segundos para volver.',
  offlineSecret: 'Nadie más ve este aviso.',
  retry: 'REINTENTAR',
  elsewhereTitle: 'ABIERTO EN OTRO LADO',
  elsewhere: 'Abriste el juego en otra pestaña o en otro dispositivo.',
  playHere: 'JUGAR AQUÍ',

  // Close a room that nobody uses.
  roomCloses: 'La sala se cerrará en',
  roomIsQuiet: 'Nadie ha hecho nada en un buen rato.',
  stay: 'SEGUIR AQUÍ',
  roomClosed: 'La sala se cerró porque nadie hizo nada en un buen rato.',

  // Explain the codes of the server.
  problems: {
    invalid_request: 'Revisa los datos e intenta de nuevo.',
    no_session: 'Ya no tienes lugar en una sala. Entra otra vez.',
    room_not_found: 'No existe una sala con ese código.',
    room_full: 'La sala está llena.',
    already_seated: 'Ya estás en una sala.',
    name_taken: 'Alguien ya usa ese nombre. Elige otro.',
    not_host: 'Solo quien creó la sala puede hacer esto.',
    not_ready: 'Aún falta alguien por estar listo.',
    invalid_options: 'Esas opciones no sirven con estos jugadores.',
    too_many_attempts: 'Demasiados intentos. Espera un momento.',
    ai_quota: 'Ahora no hay IA disponible.',
    match_started: 'La partida ya empezó.',
    unavailable: 'El servidor no está disponible. Intenta en un momento.',
  },
  rejections: {
    invalid_message: 'Eso no se pudo enviar.',
    not_allowed: 'Ahora no puedes hacer eso.',
    wrong_phase: 'Ya pasó el momento de hacer eso.',
    unreachable: 'No se puede llegar allí.',
    too_fast: 'Muy rápido. Espera un segundo.',
    quotes_topic: 'Eso copia el tema. Dilo con otras palabras.',
  },
};
