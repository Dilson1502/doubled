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
| The server sends codes, not sentences | Each player reads in their language and can change it at any moment |
| One definition of the messages, in Pydantic | `scripts/generate_types.py` writes the types of the page |
| The token of a link is computed from the identifier of its room | The server can give the link again to whoever joined with the code, without storing it. The identifier is random and never leaves the server |
| Wrong keys and new rooms are limited by network address, in memory | A guest can drop the cookie to start again, and there is a single process. The limits are wide because friends share a network |
| The cookie always asks for HTTPS | Browsers also accept it in `http://localhost`, so there is no setting that could be wrong in production. Safari may refuse it there |
| The page starts in Spanish only if the browser is in Spanish | English for everybody else, and a button in every screen changes it |
| The fonts are packages, served by nginx | The page makes no external requests |
| The screens only know the interface `Game` | The simulated match and the real one use the same screens |
| The server moves the phases, so those buttons only show the time left | Nobody can end the meeting of the others |
| Other ports than `groot` | Both can run at the same time |
| The secrets of the release belong to the repository, not to an environment | The plan of GitHub has no environments for private repositories |
| Each release copies the settings of the model from GitHub to Railway | The owner fills them in at one place |

## Rules that the owner chose

- A replaced player sees only what their character sees, so that they can come
  back without knowing more than the others.
- A player without lives keeps walking, talking and repairing, but cannot vote.
- A room has one AI at most for now, with the free limits of OpenRouter. The
  messages and the tables admit two, and `MAX_AIS_PER_ROOM` sets the limit.

## Rules that nobody has confirmed

The rules of the game leave these cases open. `backend/src/transforms` decides
them like this, and each one is easy to change:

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

The durations and the lives come from estimates, not from real matches.
