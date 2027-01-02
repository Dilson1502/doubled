# Plan

Each piece is one pull request, made in its own worktree from `main` once the
base is merged. Only the pieces of the same step run at the same time.

| Step | Piece | Needs | Owns |
|---|---|---|---|
| 0 | Base | | Everything, until it is merged |
| 1 | A. Rules engine | 0 | `backend/src/transforms` |
| 1 | B. Rooms and sessions | 0 | `backend/src/io/{readers,writers}`, `backend/src/io/postgres.py`, `backend/src/api`, `backend/src/services/lobby`, `database` |
| 1 | C. Model and AI | 0 | `backend/src/clients/llm`, `backend/src/services/ai` |
| 1 | D. Release | 0 | `.github/workflows/cd.yml`, `scripts/changed_parts.sh`, deployment section of `README.md` |
| 1 | E. Screens and map | 0 and the approved visual design | `frontend` |
| 2 | F. Real time | A, B, C | `backend/src/services/rooms`, `backend/src/api/play.py`, `backend/src/main.py` |
| 3 | G. Whole match in the browser | E, F | `frontend/src/clients`, `frontend/src/services`, `frontend/src/start.tsx` |
| 4 | H. Manuals and videos, in both languages | G and their design | `frontend/src/manual`, `docs/manual` |

## What each piece delivers

- **A.** State of a match, `apply` for each action and `build_view` for each
  player, as pure functions. Thousands of simulated matches prove that no view
  has a forbidden field, and that a replacement changes nothing for the others.
- **B.** Cookie of the guest, rooms by link and by code, options of the host,
  interview, cleaning of what expired, and `SessionRepository` and
  `RoomRepository` over Postgres.
- **C.** Adapter of OpenRouter, a `simulated` one that spends no calls, a catalog that chooses it by `LLM_PROVIDER`, the
  gate with its limits and reservations, the prompts, the validation of
  `AiTurn` and the saved sentences for when there is no answer.
- **D.** Deployment by tag `v*`, as in `groot`: checks, migrations, backend and
  page, only what changed. Names of the secrets and variables, with placeholders
  that the workflow refuses to deploy.
- **E.** Every screen of the wireframes, with invented data that follows
  `protocol.ts`, and the change of language in all of them.
- **F.** WebSocket, one queue and one clock per room, reconnection and recovery
  after a deployment.
- **G.** The screens over the real server, and a test with several browsers. The
  link of a room is `/#join=TOKEN`, so that the token never reaches the server in
  an address.

`backend/src/services/rooms` has the real time. `hub.py` finds the room of a
browser, `live_room.py` attends everything of a room one by one, `game.py` joins
the match, its clock and its saved copy, and `replacement.py` plays as an AI. An
AI acts through the same rules as a person, with the view of its character.
`walker.py` moves the character without calls to the model.

Still missing: nobody writes `game.matches` nor `game.ai_guesses`, the host
cannot remove somebody from the waiting room, and there is no personal link to
continue on another device.

The solo mode is on hold: a match would need about 450 calls to the model, by
estimate, and the free limit is 50 per day. Nobody builds the second AI yet.

## Shared contracts

The topic of each round and the repairs in pairs arrived after every piece.
[DECISIONS.md](DECISIONS.md) explains them, and the schemas have their messages:
`answer_topic`, `room_repair` and `answers`.

| Contract | File | Used by |
|---|---|---|
| Actions of the browser | `backend/src/io/schemas/actions.py` | A, E, F, G |
| Events of the server | `backend/src/io/schemas/events.py` | A, E, F, G |
| View of a player | `backend/src/io/schemas/views.py` | A, C, E, F, G |
| HTTP bodies and errors | `backend/src/io/schemas/http.py` | B, E, G |
| Guests, seats and rooms | `backend/src/io/schemas/sessions.py` | B, F |
| Calls to the model and turn of the AI | `backend/src/io/schemas/{llm,ai}.py` | C, F |
| Interfaces | `backend/src/services/interfaces.py` | B, C, F |
| Numbers of the rules | `backend/src/config/rules.py` | A, B, E |
| Map | `backend/src/config/station.py`, `GET /api/v1/station` | A, E |
| Tables | `database/migrations/versions` | B, C, F |
| Settings | `backend/src/config/settings.py`, `.env.example` | B, C, D |

`PlayerView.repaired_rooms`, `PlayerView.votes`, `RevealedEnemy.replaced_round`
and `RevealedEnemy.expelled_round` arrived after the base. They affect A, which
fills them in, C, which reads the view, and E, which draws them.

Whoever needs to change one opens a small pull request with only that change,
and the others rebase after it is merged. C needs no new table. If two pieces
need a migration, B goes first.

## HTTP and WebSocket

| Request | Body | Answer |
|---|---|---|
| `GET /api/v1/station` | | `Station` |
| `POST /api/v1/rooms` | `CreateRoomRequest` | `RoomResponse` and the cookie |
| `POST /api/v1/rooms/join` | `JoinRoomRequest` | `RoomResponse` and the cookie |
| `GET /api/v1/rooms/current` | | `LobbyView` |
| `PUT /api/v1/rooms/current/options` | `RoomOptions` | `LobbyView` |
| `PUT /api/v1/rooms/current/interview` | `InterviewRequest` | `LobbyView` |
| `POST /api/v1/rooms/current/start` | | Nothing |
| `POST /api/v1/rooms/current/rematch` | | Nothing |
| `DELETE /api/v1/rooms/current/seat` | | Nothing |
| `WS /api/v1/play` | `ClientAction` | `ServerEvent` |

The repositories and the connections to Postgres are in `app.state`, as
`sessions`, `rooms` and `pool`: use them instead of opening others. Every error
answers `Problem`. The browser never says in which room it is: the server takes it from
the seat of the cookie.

Once the match starts, the requests of the waiting room answer `match_started`,
and the page opens the WebSocket. When the database does not answer, they answer
`unavailable`, and the page may try again.

### The WebSocket

- The first message of each connection is always whole: `lobby` while the room
  waits, and `view` during a match. So a browser that comes back does not have
  to say what it had received. `n` starts at 1 in each connection.
- After `start`, everybody receives a `view`. After `rematch`, everybody
  receives a `lobby`: the same seats, link and interviews, with a new code.
  The host asks for it, when the match has ended, or anybody if the host is not
  connected.
- Nothing shortens a vote or a result: they end with their clock. If a vote
  ended when everybody has voted, its length would tell how many can vote.
- `closing` warns everybody 2 minutes before a quiet room closes, with the time
  left, and comes again without a time when somebody does something. `stay` is
  the action of its button. A browser that connects in those 2 minutes receives
  it after its first message.
- Send a `heartbeat` every 10 seconds. After 25 without any message, the server
  closes the connection.

| Closing code | Meaning | What the browser does |
|---|---|---|
| 4001 | There is no seat: no cookie, the player left or the room closed | Go to the start |
| 4002 | The same player opened the game somewhere else | Say it, and do not come back alone |
| 4003 | The room closed because nobody did anything | Go to the start and say it |
| 1012, 1013 or any other | The server restarts, or the connection is slow or lost | Connect again after 0.5, 1, 2 and 4 seconds, and then every 5 |
