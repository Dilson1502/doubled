# Doubled

One friend is lying. One isn't your friend.

Multiplayer party game for the browser, in Spanish and in English. A group of
friends shares a station with an impostor, who is one of them, and with an AI
that takes the place of somebody and writes like that person. The group wins by
finding every enemy. In each round everybody answers a question with the name of a
friend, but the impostor may get a similar one instead of the same.

[PLAN.md](docs/PLAN.md) says what comes next, and
[DECISIONS.md](docs/DECISIONS.md) why it is made this way.

## Usage

Only Docker is needed. Copy the settings and start everything:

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

The AI starts with fixed answers. To play with a real model, write
`LLM_PROVIDER=openrouter` and your key of
[OpenRouter](https://openrouter.ai/settings/keys) in `LLM_API_KEY`. The free
model also needs `LLM_ALLOWS_TRAINING=true`, which lets its provider train with
what the players write.

### Play with Cloudflare

Workers AI, of Cloudflare, has a free Gemma and
[does not train](https://developers.cloudflare.com/workers-ai/platform/data-usage/)
with what the players write. Nobody has tried it with a real key yet.

1. Create a free account in https://dash.cloudflare.com/sign-up, without a paid
   plan or a card.
2. Open [Workers AI](https://dash.cloudflare.com/?to=/:account/ai/workers-ai)
   and choose **Use REST API**.
3. Choose **Create a Workers AI API Token**, then **Create API Token**, and copy
   the token. Copy the **Account ID** of the same page too.
4. Change these lines of `.env`, with your two values instead of `replace-me`:

   ```sh
   LLM_API_KEY=replace-me
   LLM_PROVIDER=cloudflare
   LLM_BASE_URL=https://api.cloudflare.com/client/v4/accounts/replace-me/ai/v1
   LLM_MODEL=@cf/google/gemma-4-26b-a4b-it
   LLM_ALLOWS_TRAINING=false
   LLM_MAX_PER_MINUTE=60
   LLM_MAX_PER_DAY=600
   LLM_MAX_PER_AI=100
   ```

5. Start everything again with `docker compose up --build`.

The free plan stops answering when the day is spent, and never charges. The
count starts again at midnight of UTC.

Git ignores `.env`. Never write a real key in `.env.example`.

## Structure

| Folder | Role |
|---|---|
| `backend/` | Server of the game (FastAPI): rules, rooms and AI |
| `frontend/` | Page (React and TypeScript, built with Vite), served by nginx |
| `database/` | Migrations (Alembic) that define the tables of Postgres |
| `scripts/` | Checks of style, types, language and whole app |
| `docs/` | Plan and decisions |
| `.github/` | Continuous integration and deployment |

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

Play a whole match against the running app, with several players at once. It
takes from 10 to 17 minutes, and asks for the model like any match: use
`LLM_PROVIDER=simulated`. Restart the backend in the middle to see everybody
come back:

```sh
docker compose run --rm --no-deps backend python -m tests.play_match --players 5
docker compose restart backend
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

## Deployment

There is one environment, production, on Railway. Merging to `main` deploys
nothing. A tag of a commit of `main` does:

```sh
git tag v1.0.0
git push origin v1.0.0
```

The workflow [cd.yml](.github/workflows/cd.yml) repeats the checks and then,
only for the folders that changed since the last deployed release, applies the
migrations, deploys `backend` and deploys `frontend`, in that order. At the end
it asks the public page for the health of the backend. The first failure stops
the rest, and "Re-run failed jobs" tries again. To go back, revert the commit in
`main` and push another tag: an old tag does not know the newest migrations.

### Setup, only once

1. In Railway, create a project with a Postgres database (version 17 or later)
   and two empty services, `backend` and `frontend`. Do not connect them to
   GitHub, or they would deploy on every merge. Keep the environment that
   Railway creates, `production`.
2. In the settings of the database, enable the public access, which the
   migrations need.
3. Set the variables and the healthcheck of each service:

   | Service | Variables | Healthcheck path |
   |---|---|---|
   | `backend` | `PORT=8000`, `DATABASE_URL=${{Postgres.DATABASE_URL}}` | `/api/v1/health` |
   | `frontend` | `PORT=80`, `BACKEND_URL=http://backend.railway.internal:8000` | `/` |

   If the backend service has another name, `BACKEND_URL` uses the private
   domain that its Networking settings show. Generate a public domain only for
   `frontend`. Keep one replica of `backend`: the rooms live in its memory.
4. In GitHub, fill in the environment `prod` (Settings > Environments). The
   workflow refuses to deploy while one is missing or says `replace-me`:

   | Kind | Name | Value |
   |---|---|---|
   | Secret | `RAILWAY_API_TOKEN` | Token of the Railway workspace, from the account settings |
   | Secret | `DATABASE_URL` | `DATABASE_PUBLIC_URL` of the database |
   | Secret | `LLM_API_KEY` | Key of [OpenRouter](https://openrouter.ai/settings/keys) |
   | Variable | `RAILWAY_PROJECT_ID` | ID of the project, which its address in Railway shows |
   | Variable | `RAILWAY_BACKEND_SERVICE` | Name of the backend service: `backend` |
   | Variable | `RAILWAY_FRONTEND_SERVICE` | Name of the page service: `frontend` |
   | Variable | `APP_URL` | Public address of the page, with `https://` |

   These variables have the same names and values as in
   [.env.example](.env.example): `MAX_AIS_PER_ROOM`,
   `ROOM_QUIET_MINUTES`, `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`,
   `LLM_MAX_PER_MINUTE`, `LLM_MAX_PER_DAY` and `LLM_MAX_PER_AI`. `LLM_ALLOWS_TRAINING` is optional: only `true` lets the
   provider train with what the players write, and some free models need it.

Each release copies `LLM_API_KEY` and that last group to the backend service.
Change them in GitHub, not in Railway, and push a tag.
