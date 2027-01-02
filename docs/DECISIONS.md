# Decisions

| Choice | Reason |
|---|---|
| Structure, checks and release of the repository `groot` | The owner knows it and asked for it |
| React and TypeScript, built with Vite and served by nginx | The owner asked for them, instead of the plain JavaScript of `groot` |
| The map is SVG drawn by React, without a game engine | The wireframes already draw it so, and there are 17 x 17 tiles and 8 characters at most |
| The backend stays in Python | Same as `groot`. The page takes its types from it |
| TypeScript 6 | `typescript-eslint` does not support 7 yet |
| The server decides everything | A modified browser must not see roles or cross walls |
| No Redis: the rooms live in memory and Postgres keeps a copy | Only three containers for now. It asks for a single backend process |
| A lease with an epoch in `live.rooms` | After a deployment, the old process cannot write over the new one |
| Each room is one task with one queue and one clock | Two messages of a room never compete, and a slow room does not stop the others |
| The match is saved before telling a phase, a replacement, an elimination or a result | What somebody has seen never changes after a restart. The rest is copied every 2 seconds, so a restart can lose that much walking or chat |
| Without Postgres, the match waits at the next of those facts, for 5 minutes at most | Going on could tell something that a restart would undo |
| After a restart, the match continues where it stood | Nobody loses time of a phase because of a deployment |
| A room closes when nobody does anything for `ROOM_QUIET_MINUTES`, 15 by default | An open page keeps its WebSocket alive for ever, and the server would pay for it. The heartbeat, the language and coming back do not count, because the page sends them alone |
| The end of a quiet room is `expires_at` in `live.rooms` | It survives a lost connection and a restart, and the same cleaning deletes the rooms that nobody attends. Each live room uses its own clock, so there is no other task that looks at all of them |
| A saved match of another version that cannot be read closes its room | The state only lives for minutes, so it has no migrations |
| The first message of each connection is whole | Repeating what was missed would need a history of each player |
| The health check does not ask Postgres | A failure of the database must not end the games in memory |
| Personal data in `live`, results in `game` | One is deleted with the room, and the other one is kept without names |
| OpenRouter behind `LlmProvider` | Changing the provider means a new adapter and other variables |
| One gate for every call to the model | All the rooms share the limits per minute and per day |
| Every call is written in Postgres before it is sent, and nothing is sent twice | Two processes respect the same limits during a deployment. A retry would take the turn of another room |
| A match reserves all the calls of its AI before it starts | It never runs out in the middle, unless another program spends the same account |
| The model answers in JSON, checked by us | The free model says that it does not enforce a schema |
| Nemotron 3 Ultra, instead of Gemma 4 | On 2026-12-30, the free Gemma refused all of about 60 calls, because its users share a limit. Nemotron answered 18 of 19, most in about a second, in both languages |
| Cloudflare is ready as another provider | It has the same Gemma, says that it does not train with the texts, and gives 10,000 free units a day, for about 600 calls. Nobody has tried it with a real key yet |
| `LLM_ALLOWS_TRAINING` is a setting of its own | The free Nemotron trains with what it receives. Nobody accepts that by only changing the model |
| Without an answer, the AI uses a saved sentence or stays silent | The match goes on when the model fails. A silence is normal in a chat |
| The notice names the provider and the model of the settings, and says if it may train with the texts | Changing the provider changes the notice, without touching the page. Everybody reads it before the interview |
| The server sends codes, not sentences | Each player reads in their language and can change it at any moment |
| One definition of the messages, in Pydantic | `scripts/generate_types.py` writes the types of the page |
| The token of a link is computed from the identifier of its room | The server can give the link again to whoever joined with the code, without storing it. The identifier is random and never leaves the server |
| Wrong keys and new rooms are limited by network address, in memory | A guest can drop the cookie to start again, and there is a single process. The limits are wide because friends share a network |
| The cookie always asks for HTTPS | Browsers also accept it in `http://localhost`, so there is no setting that could be wrong in production. Safari may refuse it there |
| The page starts in Spanish only if the browser is in Spanish | English for everybody else, and a button in every screen changes it |
| The fonts are packages, served by nginx | The page makes no external requests |
| The videos are drawn by the page, with captions | The language can change in the middle of one |
| The videos have no voice | The owner prefers them so. Their captions and drawings explain everything |
| The sounds and the music of the game are computed once from our own notes, and kept in the page | The owner chose this style, called Arcade, among four, and wants no problem with rights. [SOUNDS.md](SOUNDS.md) has their origin |
| One mute button in the bar, and one volume in the help | They rule everything that goes out through `services/audio.ts` |
| The screens only know the interface `Game` | The simulated match and the real one use the same screens |
| The server moves the phases, so those buttons only show the time left | Nobody can end the meeting of the others |
| Other ports than `groot` | Both can run at the same time |
| The secrets of the release belong to the environment `prod` of GitHub | Only the jobs that deploy can read them, as in `groot` |
| Each release copies the settings of the model from GitHub to Railway | The owner fills them in at one place |

## How a replacement stays hidden

- The AI walks with the habits that the person showed in that match: how long
  they rest, how often they go to a stop and how often they repair.
- It decides from the view of its character, and stays still while it writes.
- It never asks for the meeting, because that would draw attention to it.
- When the replaced person leaves or loses the connection, the others receive
  nothing: the character goes on.
- It answers the topic of every round with the plan of one single call, made
  when it takes the character. Without an answer of the model, it names
  somebody at random. Nobody sees when anybody answers.
- It helps whoever asks for a repair after a moment, and not always. Asking for
  help looks the same for a person and for an AI.
- What it does keeps a room open like what a person does. Otherwise, the notice
  that a quiet room is going to close would tell that only an AI is moving.
- After a restart, the AI keeps its persona and its calls, but forgets whom it
  had seen before.

## What sounds, and when

Friends play in the same room, so everybody hears every phone. During a match,
a phone only plays what all the others play at the same moment.
`services/public_match.ts` chooses what may sound, and never reads the secrets
of the player.

| Moment | What sounds | Who hears it |
|---|---|---|
| From the first touch until the match starts | Calm music, and each touch | That phone |
| Waiting room | Somebody comes, goes or is ready | Every phone |
| Map, topic, meeting and votes | Calm music in the map and tense music in the rest, at the place that the clock of the server says, and a tap of wood in each of the last 5 seconds | Every phone, together |
| Start of a round, the topic, the answers or a vote | A signal for each | Every phone |
| Repair or sabotage | A signal for each | Every phone |
| Message in a meeting | The same note, whoever writes | Every phone, with the author |
| Result and end | Right, wrong or nobody; victory or defeat | Every phone |
| Touches, footsteps, messages in a room and refused actions, in a match | Short notes | Only who says that they use headphones |

These stay silent on purpose:

- Being replaced, eliminated or expelled, losing a life, and the role.
- The actions of the impostor. The signal of a sabotage comes from the server,
  the same for everybody.
- A message in a room: two phones that sound together would tell who was with
  whom, and so who eliminated somebody.
- Every touch during a match: a message or a step without a touch before it
  would tell that an AI did it.

Everything that sounds is also on the screen, so the game works without sound.

## Rules that the owner chose

- A replaced player sees only what their character sees, so that they can come
  back without knowing more than the others.
- A player without lives keeps walking, talking and repairing, but cannot vote.
- A room has one AI at most for now, with the free limits of OpenRouter. The
  messages and the tables admit two, and `MAX_AIS_PER_ROOM` sets the limit.
- Each round has a topic: a question that everybody answers with the name of a
  friend. The impostor gets a similar one, but not the same, and the AI tries
  to blend in with the one of the group. The topics are random and clean.

## Rules that nobody has confirmed

The rules of the game leave these cases open. `backend/src/transforms` decides
them like this, and each one is easy to change:

- The topic of the impostor is different in 3 of 5 rounds, or in 2 of 3. In a
  simulated match, a different topic in every round gave the impostor away far
  too often. Change `ROUNDS_WITH_OTHER_TOPIC` in `backend/src/config/rules.py`.
  Everybody knows how many rounds, and only the impostor knows which ones.
- There are 20 seconds to answer. All the answers appear together in the
  meeting, which never shows the topic. The chat returns a message that copies
  the topic of its author. It compares with no other topic, because the
  impostor could use it to guess the one of the group.
- A repair needs two people in the same room for 5 seconds. With 4 players or
  fewer, one alone can do it in 10 seconds. Nobody can eliminate whoever
  repairs, and whoever repairs cannot eliminate or sabotage.
- The goal is 6 repairs, or 4 in a match of 3 rounds. A sabotage takes 1.
- The page suggests 6 to 8 players, but a match can start with 4.
- Exactly half of the players in play are enough to accuse, even if all the
  others vote for nobody. Two names with the same votes are a tie.
- The group wins if it expelled an enemy and none is left. An impostor who
  leaves the match does not give the victory, but does not prevent it either.
- An encounter ends 30 seconds after its first line. The group of that zone can
  talk again when somebody comes or goes, or in the next round.
- Everybody goes to the table of the hallway for the meeting, and starts the
  next round there.
- An elimination can also happen in the hallway, if there is nobody else.
- Without AIs, the clue changes in the meeting that announces the elimination,
  because an earlier change would reveal the moment.
- Walking a tile takes 250 ms.
- Votes and results last their whole time. Ending when everybody has voted would
  tell how many can vote.
- Whoever is away for 60 seconds leaves the match. After a restart, the 60
  seconds start again.
- A rematch goes back to the waiting room, with the same seats, link and
  interviews, and a new code. The host asks for it, or anybody if the host is
  not connected.
- A room closes after 15 minutes without anybody doing anything, also after the
  end of a match. Everybody reads a notice 2 minutes before, and any of them can
  keep it open. Leaving the room does not count.

The durations and the lives come from estimates, not from real matches.
