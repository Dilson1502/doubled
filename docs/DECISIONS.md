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
| The server sends codes, not sentences | Each player reads in their language and can change it at any moment |
| One definition of the messages, in Pydantic | `scripts/generate_types.py` writes the types of the page |
| The page starts in Spanish only if the browser is in Spanish | English for everybody else, and a button in every screen changes it |
| The fonts are packages, served by nginx | The page makes no external requests |
| The screens only know the interface `Game` | The simulated match and the real one use the same screens |
| The server moves the phases, so those buttons only show the time left | Nobody can end the meeting of the others |
| The token of a link is computed from the identifier of its room | The server can give the link again to whoever joined with the code, without storing it. The identifier is random and never leaves the server |
| Wrong keys and new rooms are limited by network address, in memory | A guest can drop the cookie to start again, and there is a single process. The limits are wide because friends share a network |
| The cookie always asks for HTTPS | Browsers also accept it in `http://localhost`, so there is no setting that could be wrong in production. Safari may refuse it there |
| Other ports than `groot` | Both can run at the same time |

## Rules that the owner chose

- A replaced player sees only what their character sees, so that they can come
  back without knowing more than the others.
- A player without lives keeps walking, talking and repairing, but cannot vote.
- A room has one AI at most for now, with the free limits of OpenRouter. The
  messages and the tables admit two, and `MAX_AIS_PER_ROOM` sets the limit.

The durations and the lives come from estimates, not from real matches.
