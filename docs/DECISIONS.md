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
| Other ports than `groot` | Both can run at the same time |
| The secrets of the release belong to the repository, not to an environment | The plan of GitHub has no environments for private repositories |
| Each release copies the settings of the model from GitHub to Railway | The owner fills them in at one place |

## Rules that the owner chose

- A replaced player sees only what their character sees, so that they can come
  back without knowing more than the others.
- A player without lives keeps walking, talking and repairing, but cannot vote.
- A room has one AI at most for now, with the free limits of OpenRouter. The
  messages and the tables admit two, and `MAX_AIS_PER_ROOM` sets the limit.

The durations and the lives come from estimates, not from real matches.
