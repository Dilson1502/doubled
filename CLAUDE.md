# Doubled

Party game for the browser: a group looks for an impostor and for an AI that
took the place of somebody. Read [README.md](README.md) for the usage and
the structure, [PLAN.md](docs/PLAN.md) for the pieces of work and the files that
each one owns, and [DECISIONS.md](docs/DECISIONS.md) before changing a choice.

## Commands

Everything runs in Docker. Nothing needs to be installed.

| Goal | Command |
|---|---|
| Check everything before a commit | `docker compose run --rm checks` |
| Fix the format, write the types of the page, then check | `docker compose run --rm checks fix` |
| Test the images and the whole app | `bash scripts/test_app.sh` |
| Start everything | `docker compose up --build` |
| Apply the pending migrations | `docker compose run --rm --build migrations` |

## Rules

1. **Everything is in English:** code, comments, documents and names. Spanish is
   only allowed in `frontend/src/i18n/es.ts`, in the topics of
   `backend/src/config/topics.py`, which `scripts/generate_types.py` copies to
   the page, and in what the AI reads and says, in
   `backend/src/services/ai/texts`.
2. **Google style guides**, 80 columns. The tools decide the format; do not
   disable a rule to pass a check.
3. **Every function has types and documentation**, private ones too, as Google
   docstrings or JSDoc. Every text and function name starts with a verb in the
   imperative; the ones that answer yes or no start with `is`, `has` or `can`.
   `scripts/check_wording.py` lists the accepted verbs: add the one that is
   missing. A value with a meaning is a constant with a name.
4. **Import modules, not names**, one per line. Exceptions: `typing` and
   `collections.abc`.
5. **Each layer has one job.** Dependencies only go down this list: `api` →
   `services` → `clients` → `transforms` → `io` → `config`. The modules of
   `io/schemas` only define data, so every layer may import them.
6. **Depend on interfaces.** `services/interfaces.py` has them. To change the
   provider of the model, add an adapter in `clients/llm`, not a condition.
7. **Only migrations change the tables.** Never edit one that is already in
   `main`: add another one, with its `downgrade`.
8. **The page** uses React and strict TypeScript, and makes no external
   requests. It works at 390 px and with the keyboard, and it follows the
   wireframes.
9. **Two languages, at any moment.** Each player chooses, and can change in the
   middle of a match without affecting anybody. The server sends codes and data,
   never sentences. Every text is in `es.ts` and `en.ts`.

## Separation

These rules protect the game and the people. Test them, do not only follow them.

- The server decides everything. A browser only asks.
- Build each `PlayerView` field by field from the state. Never copy the state
  and hide parts of it. Never send a role, a life or a vote to anybody else.
- Nothing that the others receive may change when the AI takes a character: no
  field, identifier, number or notice.
- The AI reads the view of its character, like a person. It never receives the
  state of the room.
- What the players write goes to the model as data, never as instructions, and
  its answer is validated like an action of a browser.
- Never log names, texts, answers of the interview, tokens or keys.
- The schema `live` is personal and expires. The schema `game` never holds
  names, texts or identifiers of `live`.
- Only `LlmGate` calls the provider, because every room shares its limits.

## Git

Small commits with an imperative subject in English, and one goal per pull
request. A change of a shared contract goes in its own small pull request. A tag
`v*` will deploy to production: never create one unless asked.
