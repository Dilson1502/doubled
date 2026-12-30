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
| Nemotron 3 Ultra, instead of Gemma 4 | On 2026-12-30, the free Gemma refused all of about 60 calls, because its users share a limit. Nemotron answered all of them in about a second, in both languages |
| `LLM_ALLOWS_TRAINING` is a setting of its own | The free Nemotron trains with what it receives. Nobody accepts that by only changing the model |
| Without an answer, the AI uses a saved sentence or stays silent | The match goes on when the model fails. A silence is normal in a chat |
| The server sends codes, not sentences | Each player reads in their language and can change it at any moment |
| One definition of the messages, in Pydantic | `scripts/generate_types.py` writes the types of the page |
| Other ports than `groot` | Both can run at the same time |

## Rules that the owner chose

- A replaced player sees only what their character sees, so that they can come
  back without knowing more than the others.
- A player without lives keeps walking, talking and repairing, but cannot vote.
- A room has one AI at most for now, with the free limits of OpenRouter. The
  messages and the tables admit two, and `MAX_AIS_PER_ROOM` sets the limit.

The durations and the lives come from estimates, not from real matches.
