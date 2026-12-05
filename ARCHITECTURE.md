# How AI Arcade fits together

Five programs, one rule: **the model writes words; Python code decides outcomes.** Setting up and running is in
[DEVELOPING.md](DEVELOPING.md).

## The diagram

```mermaid
flowchart LR
    B["Browser<br/>(the player)"] -- "/api/... + cookie" --> W["Nuxt 4 page<br/>:3100<br/>server/api/[...path].ts"]
    W -- "allowed paths only<br/>+ X-Forwarded-For" --> G["Gateway (FastAPI)<br/>:8300<br/>accounts, JWT, limits,<br/>leaderboards"]
    G --- P[("Postgres<br/>accounts, results")]
    G --- R[("Redis<br/>rate limits,<br/>signed-out tokens")]
    G -- "X-Internal-Secret<br/>X-Player-ID<br/>X-Request-ID" --> M["Midnight Mansion<br/>:8301 LangGraph"]
    G -- same --> K["Fridge Wars<br/>:8302 CrewAI"]
    G -- same --> Q["Quiz Showdown<br/>:8303 Google ADK"]
    M --> L{{"Model<br/>(from .env, or the<br/>practice model)"}}
    K --> L
    Q --> L
    G -. "reset mails" .-> X["Mailpit<br/>(test mailbox)"]
```

- The browser talks **only** to the page's own `/api`. It never sees the gateway, a game, a model name or a key.
- The gateway is the **only** door to the games. The games accept a call only with the internal secret, and on this
  computer they listen on `127.0.0.1` only (in Docker: only on Docker's own network, with no published port).
- The games call the model through `shared/arcade.py`, which picks the provider and model from `.env`
  (`LLM_PROVIDER=fake` gives the free practice model).

## The path of one click

Example: in Midnight Mansion the player asks Victor "Where were you during the blackout?"

1. **Browser → page.** The page (`web/app/composables/useApi.ts`) sends
   `POST /api/games/mystery/games/{id}/ask/stream` with `{"suspect": "s1", "question": "..."}`. The browser adds the
   `arcade_access` cookie by itself: it is `HttpOnly`, so the page's code can never read it.
2. **Page → gateway.** The page's server (`web/server/api/[...path].ts`) checks the path against an allow-list
   (`health`, `auth`, `me`, `account`, `games`, `leaderboard`; plain letters only, no `..`). Anything else gets 404
   and never leaves the page. It passes on only `content-type`, `cookie` and `accept`, plus its own
   `X-Forwarded-For` (the player's address, for the rate limits), drops the query string, and calls
   `http://127.0.0.1:8300/games/mystery/games/{id}/ask/stream`.
3. **Gateway: who is this?** `security.current_player` reads the `arcade_access` cookie, checks the JWT's signature,
   expiry and algorithm (HS256 with `JWT_SECRET`), checks that the token was not signed out (Redis) and that the
   account's token version still matches (a password change signs out everywhere). No valid cookie: 401.
4. **Gateway: is this allowed?** `check_game_limits` takes one "action" from the player's rate limit (30 a minute),
   and for a move that calls the model, one from the daily budget (300 a day). New games have their own limit
   (10 an hour). Too many: 429 with `Retry-After`.
5. **Gateway → game.** `proxy.forward` checks the path against the game's own allow-list (`proxy.ALLOWED_PATHS`),
   limits the body to 16 kB, and calls the mystery service with `X-Internal-Secret`, `X-Player-ID` (the player's
   public Game ID, never the email) and `X-Request-ID` (one ID for this click in every log).
6. **Game.** `from_gateway` checks the internal secret. The game loads the saved game **for that player only**
   (another player's game ID gives 404), runs the input guard, then the LangGraph step: the model gets the suspect's
   card and the question, never the culprit. Code checks the answer (the output guard), counts the question and
   decides if the game is over.
7. **Model.** The model writes Victor's reply. The call is timed and recorded (tokens, cost, model) as one
   `model_call` log line, and in a trace if traces are on.
8. **Back.** The reply streams word by word: game → gateway → page → browser. When a game ends, the game's answer
   holds a `report`; only the gateway reads it, checks it (`results.check_report`) and saves the result once.
   The page never sends a score.

Every answer carries `Cache-Control: no-store` and the request ID in `X-Request-ID`.

### Signing in, and how the cookie travels

- `POST /api/auth/login` → the gateway checks the password (Argon2) and sets two cookies: `arcade_access` (15
  minutes, `Path=/`, `SameSite=Lax`) and `arcade_refresh` (7 days, `SameSite=Strict`). Both are `HttpOnly`, and
  `Secure` when served over HTTPS.
- The gateway sets the refresh cookie on `/auth`. The browser sees the gateway under `/api`, so the page rewrites it
  to `Path=/api/auth` (`pageCookie`), and it is sent only to the sign-in routes.
- When the access cookie runs out, the gateway answers 401. `useApi` calls `/api/auth/refresh` once, which gives a
  new pair and cancels the old refresh token, and repeats the call. If that fails too, the player goes to the
  sign-in page.

## The failure path: what the player sees

| What went wrong | Who notices | Answer | What the player sees |
|---|---|---|---|
| Too many tries (sign-in, moves, new games, daily budget) | gateway `limits.py` | 429 + `Retry-After` | "Too many tries. Try again in 42 seconds." counting down |
| Not signed in, or the sign-in ran out and could not be renewed | gateway `security.py` | 401 | The sign-in page, then back to the same page |
| Another player's game, or a path that does not exist | page allow-list, gateway allow-list, game | 404 | "There is no game with that ID." (another player's game looks the same as no game), or "There is no such page." |
| A move that is not allowed (game over, already answered) | the game's rules in code | 409 / 400 | The game's own message, for example "You already have a dish cooking." |
| The model is slow | gateway (60 s per call to a game) | 504 | "The game took too long to answer. Please try again." |
| The model fails while a suspect is talking | mystery service | the stream ends | "(The suspect stopped talking. Please try again.)" |
| A kitchen order fails in the background | kitchen `jobs.py` | order status `failed` | "The kitchen had a problem and nothing was served. Please try again." |
| A game crashes | gateway `proxy.passthrough` | 502 | "Something went wrong inside the game. Please try again." (never a stack trace) |
| A game is not running | gateway `proxy.forward` | 503 | "This game is not running right now. Please try again later." |
| The gateway is not running | the page's server | 503 | "The arcade is not running right now. Please try again soon." |

Every error has the same shape, `{"code": "...", "message": "..."}`, and the page shows the message in one banner
(`ProblemBanner.vue`). Every failure is also one log line with the request ID and the reason, so it can be followed
with `scripts/check_logs.py --request req_...`.

## Endpoints

The browser uses these under `/api` (the page adds `/api`; the gateway itself has no `/api`). The full, live list is
at http://127.0.0.1:8300/docs while the gateway runs.

| Method and path | Sign-in | What it does |
|---|---|---|
| `GET /health` | no | The gateway is up |
| `GET /health/games` | no | Each game: up or down |
| `POST /auth/register` | no | Make an account: `email`, `username`, `password`, `password_again` |
| `POST /auth/login` | no | Sign in: `email`, `password`; sets the two cookies |
| `POST /auth/refresh` | refresh cookie | New cookies, old refresh token cancelled |
| `POST /auth/logout` | yes | Sign out here |
| `POST /auth/logout-all` | yes | Sign out on every device |
| `POST /auth/forgot` | no | Send a reset link (same answer whether or not the email has an account) |
| `POST /auth/reset` | no | New password with the token from the link |
| `GET /me` | yes | Username and Game ID |
| `GET /me/results` | yes | Your own finished games, wins, points and effort per game (profile page) |
| `GET /me/recent` | yes | Your last 10 finished games, newest first (profile page) |
| `GET /me/achievements` | yes | Every achievement with your progress; code decides them from finished games (profile page) |
| `POST /account/password`, `/account/username`, `/account/delete` | yes | Change the password or username, or delete the account (needs the current password) |
| `GET /leaderboard/{game}` | yes | One board: username, Game ID and score, never an email |
| `GET, POST /games/{game}/...` | yes | Passed on to the game, only for the paths below |

The paths each game allows (`proxy.ALLOWED_PATHS`), after `/games/{game}/`:

| Game | Paths |
|---|---|
| mystery | `GET case`, `POST games`, `GET games/{id}`, `POST games/{id}/ask`, `POST games/{id}/ask/stream`, `POST games/{id}/search`, `POST games/{id}/files`, `POST games/{id}/accuse`, `POST games/{id}/confirm` |
| kitchen | `GET allergens`, `POST orders`, `GET orders/{id}` |
| quiz | `GET topics`, `POST games`, `GET games/{id}`, `POST games/{id}/next`, `POST games/{id}/answer`, `POST games/{id}/finish` |

Each game also has `GET /health`, which needs no secret and says nothing about any player.

## Where data lives

| Data | Developer build | Docker (`docker-compose.yml`) |
|---|---|---|
| Accounts, results | Postgres in Docker (127.0.0.1:5442) | Postgres container, internal network only |
| Rate limits, signed-out tokens | Redis in Docker (127.0.0.1:6390) | Redis container, internal network only |
| Mystery games in progress | `mystery/saves/games.db` (SQLite, LangGraph checkpoints) | the `mysterysaves` volume |
| Kitchen orders, quiz games | in the game's memory (lost when it stops) | the same |
| Secrets (`INTERNAL_SECRET`, `JWT_SECRET`) | `.env`, or made at start by `start_all.ps1` | made once by the `keys` container, in the `keys` volume |
| Logs | the windows, or `logs/` with `LOG_DIR` | `docker compose logs` |
