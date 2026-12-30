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
| 3 | G. Whole match in the browser | E, F | `frontend/src/clients`, `frontend/src/services` |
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
- **G.** The screens over the real server, and a test with several browsers.

To use the AI, F creates one of each per process, with `app.state.pool`: the
provider of `clients/llm/catalog.py`, `LlmUsageWriter`, `SharedLlmGate` and
`QuotaKeeper`. It reserves the calls before the match, creates the persona and
an `AiPlayer` when somebody is replaced, and passes it the view of the
character. `talk` says what to send and when, and `vote` gives both votes. F
checks the turn of control and the rules, as for a person, and it also moves the
character, without calls to the model.

The solo mode is on hold: a match would need about 450 calls to the model, by
estimate, and the free limit is 50 per day. Nobody builds the second AI yet.

## Shared contracts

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
| `DELETE /api/v1/rooms/current/seat` | | Nothing |
| `WS /api/v1/play` | `ClientAction` | `ServerEvent` |

F writes `start` and the WebSocket; the rest exists. The repositories and the
connections to Postgres are in `app.state`, as `sessions`, `rooms` and `pool`:
use them instead of opening others. Every error answers
`Problem`. The browser never says in which room it is: the server takes it from
the seat of the cookie.

Once the match starts, the requests of the waiting room answer `match_started`,
and the page opens the WebSocket. When the database does not answer, they answer
`unavailable`, and the page may try again.
