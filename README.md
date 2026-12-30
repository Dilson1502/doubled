# Doubled

One friend is lying. One isn't your friend.

Multiplayer party game for the browser, in Spanish and in English. A group of
friends shares a station with an impostor, who is one of them, and with an AI
that takes the place of somebody and writes like that person. The group wins by
finding every enemy.

[PLAN.md](docs/PLAN.md) says what comes next, and
[DECISIONS.md](docs/DECISIONS.md) why it is made this way.

## Usage

Only Docker is needed. Copy the settings, write your key of
[OpenRouter](https://openrouter.ai/settings/keys) in `LLM_API_KEY`, and start
everything:

```sh
cp .env.example .env
docker compose up --build
```

| Part | Address | To change the port |
|---|---|---|
| Page | http://localhost:8180 | `APP_PORT` |
| API and its documentation | http://localhost:8100/docs | `BACKEND_PORT` |
| Database, with Adminer | http://localhost:8181 | `ADMINER_PORT` |

They are only open on this computer. In Adminer, choose the system `PostgreSQL`,
the server `postgres`, the user `doubled`, the password of `.env` (`local`) and
the database `doubled`.

To review the screens one by one, with data already in place, open
http://localhost:8180/?scene=list. To play alone against invented people, without
using the server, open http://localhost:8180/?scene=demo.

Git ignores `.env`. Never write a real key in `.env.example`.

## Structure

| Folder | Role |
|---|---|
| `backend/` | Server of the game (FastAPI): rules, rooms and AI |
| `frontend/` | Page (React and TypeScript, built with Vite), served by nginx |
| `database/` | Migrations (Alembic) that define the tables of Postgres |
| `scripts/` | Checks of style, types, language and whole app |
| `docs/` | Plan and decisions |
| `.github/` | Continuous integration |

The first three folders have their own `Dockerfile` and `tests/`, and
`docker-compose.yml` joins them.

| Layer of `backend/src` | Role |
|---|---|
| `config` | Settings of the environment, numbers of the rules and map |
| `io` | Data definitions (`schemas`), and what reads and writes Postgres |
| `transforms` | Logic of the game, without input or output |
| `clients` | External services, such as the language model |
| `services` | Use cases, and the interfaces that they need |
| `api` | HTTP and WebSocket |

| Folder of `frontend/src` | Role |
|---|---|
| `screens` | One file per screen, without knowing who answers |
| `components` | What several screens draw: characters, map, chat and buttons |
| `services` | Logic without DOM: the interface `Game`, the game over the server, what each event changes and the geometry of the map |
| `simulation` | A `Game` without a server, and the scenes of `?scene=` |
| `clients` | Requests to the backend, and the WebSocket |
| `manual` | Place of the manual and the videos |
| `i18n` | Every text, in both languages |

`start.tsx` chooses the `Game`: `OnlineGame`, or `SimulatedGame` with `?scene=`. `protocol.ts` has the types of the messages: a
script writes it from `backend/src/io/schemas`.

## Contributing

[CLAUDE.md](CLAUDE.md) has the rules of the code. This command checks the
language, the style, the types and the tests:

```sh
docker compose run --rm checks
```

Fix the format and write the types of the page before checking:

```sh
docker compose run --rm checks fix
```

Build every image and test the whole app with a temporary database. It needs
Bash and does not touch your data:

```sh
bash scripts/test_app.sh
```

GitHub Actions runs both on every pull request and every merge to `main`.

To work on several branches at the same time, create a worktree for each one in
`.claude/worktrees`, and give each `.env` its own `COMPOSE_PROJECT_NAME` and
ports.

## Database

`docker compose up` applies the pending migrations. To write a new one, create
its file and fill in `upgrade` and `downgrade`:

```sh
docker compose run --rm migrations alembic revision --rev-id 0002 -m "add a column"
```

The schema `live` holds personal data that expires, and `game` holds results
without names or texts.
