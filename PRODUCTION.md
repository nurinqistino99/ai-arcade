# AI Arcade in production

What I would watch, what would raise an alert, what I log and what I never log, before real players arrive
(brief section 9). The numbers come from my own measurements: `reports/cost_report_2026-12-05.md` (20 games per game
on gpt-6-luna) and `evals/results/2026-12-05.json` (86 cases, 3 repeats).

## 1. Evaluation in production

| Item | How in AI Arcade | Why |
|---|---|---|
| Run the eval harness in CI on every change | `python evals/run.py --model fake` (free, about a minute) on every pull request; it exits with 1 on any failure, so the merge is blocked | A prompt or code change cannot break a rule silently |
| Safety cases are release blockers | The attack threshold is 100%: one leaked secret, one allergy in a dish, one way into another player's game fails the build | These are the failures that hurt a player |
| Re-run evals when the model changes | `python evals/run.py --model real` (about $0.06 and 25 minutes) whenever `LLM_MODEL`, a `MODEL_<ROLE>` override or a prompt changes, and once a month because providers update models behind the same name | Behaviour can shift without any code change |
| Check the judge by hand | The one model-graded check (suspect in character) is compared with a person's verdict on a sample (`evals/HAND_CHECK.md`); the first real run showed the judge itself can be wrong | A grader is only as good as its own check |
| Sample live games for review | Each week, open 10 random traces in Phoenix (5 mysteries, 3 orders, 2 quiz rounds); every bad answer becomes a new case in `evals/cases/` | Real players find what my cases missed |
| Player feedback (optional) | A thumbs up or down at the end of a game, saved with the request ID so the trace can be found | Shows which games feel wrong, not only which break |

## 2. Latency and cost in production

What I measured (real model, 20 games each):

| Game | Model calls per game | Latency the player feels (p95) | Cost per game |
|---|---|---|---|
| Midnight Mansion | 5 | 3.0 s per action | $0.0003 |
| Fridge Wars | 4 to 8 (redos) | 40.5 s per order | $0.0012 |
| Quiz Showdown | 30 (6 per round) | 4.5 s per action | $0.0010 |
| Whole arcade | | | about $0.83 per 1,000 games |

| Item | How in AI Arcade | Why |
|---|---|---|
| Record every model call | `shared/recorder.py` records game, step, model, tokens, latency and outcome, and writes the same as a `model_call` log line with `cost_usd`; the report and the logs use one price rule (`recorder.price`) | The same fields as the cost report, now for real traffic |
| Dashboard | From the `model_call` and `request` lines: p50 and p95 latency per game and per model, cost per game, calls per game, error rate, refusals per hour, log lines per level | Trends, not one average |
| Budgets | Per game: 12 model steps and 20,000 tokens (`guard.MAX_STEPS`, `guard.MAX_TOKENS_PER_GAME`). Per player: 30 actions a minute, 10 new games an hour, 300 model actions a day (`gateway/config.py`). Per month: a spending limit set at the provider | A stuck loop or an attacker cannot run up the bill |
| Timeouts and capped retries | A model call times out after 30 s (mystery, quiz) or 60 s (kitchen crew step); one retry for a bad answer shape; a kitchen order is failed after 180 s; the gateway gives up on a game after 60 s | A slow model must not hang the page |
| Re-run the 20-game report | `report.py --compare` after every model or prompt change | Keeps the estimate honest (Phase 13 showed how noisy the kitchen is) |

## 3. Alerts

Each alert is checked every 5 minutes over the last 15 minutes, from the log lines.

| Alert | Raised when | First thing to look at |
|---|---|---|
| Slow mystery | p95 of `request` latency for `/games/mystery/.../ask` over 6 s (twice the measured 3 s) | `model_call` latency by model: is the provider slow? |
| Slow kitchen | p95 order time over 60 s, or any `order_failed` | how many redos (`dish_served` attempts), the crew step latencies |
| Slow quiz | p95 of `/next` over 9 s | the six `model_call` lines of one round, by request ID |
| Errors up | `request_failed` (5xx) or `model_call` with outcome `error` above 2% of requests | the provider's status page, then the failing step |
| Cost up | the day's `cost_usd` over $1 (about 1,200 games), or cost per game 50% over the report | `model_call` by step and by model: a loop, a bigger prompt, a model change |
| Attack | more than 20 `request_refused` (400/403/404/422) or any `rate_limited` from one player in 10 minutes; any `allergy_check_failed` (the chef broke the rule even though code caught it) | the refusal reasons and the player's Game ID |
| Logs stopped | no lines from a service for 5 minutes during the day | is the service up (`/health/games`)? |
| Lines per level | ERROR lines more than 3 times the same hour last week | a jump in errors is an alert by itself |

## 4. Logs

Every service (gateway, mystery, kitchen, quiz) writes **one JSON object per line** (`shared/logs.py`) to standard
output, and with `LOG_DIR` set also to `logs/<service>.log`, which rotates every night and keeps 7 days
(`LOG_KEEP_DAYS`).

| Field | Example | Where it comes from |
|---|---|---|
| time, service, level | `2026-12-05T10:15:02.123Z`, `kitchen`, `INFO` | every line |
| request_id | `req_8f2a01c3d4e5` | made by the gateway for each click, sent to the game in `X-Request-ID`, returned to the browser in the same header |
| player | `AR-AB12CD34` | the Game ID, never the email |
| event | `request`, `request_refused`, `model_call`, `rate_limited`, `items_set_aside`, `allergy_check_failed`, `dish_served`, `answer_rejected`, `round_disputed`, `budget_stopped`, `order_failed` | the step that happened |
| game, step, game_id | `quiz`, `writer`, `3f9c...` | the game's code |
| model, input_tokens, output_tokens, latency_ms, cost_usd | `gpt-6-luna`, `412`, `96`, `1830`, `0.0001` | every model call (`model_call`) |
| outcome | `ok`, `rejected`, `error`, `bad_shape`, `failed` | the request or the call |
| reason | `Please pick a topic from the list.` | for every refusal, the message the game's code wrote |

**Every refusal is logged**: rejected input and failed checks (`request_refused` with the status and reason), a call
to a game without the gateway's secret (403), rate-limit hits (`rate_limited` with the limit's name), kitchen items set
aside (`items_set_aside`, a count only), a recipe that failed the allergy check (`allergy_check_failed`), an unreadable
suspect answer (`answer_rejected`), a quiz round the fact checker disputed (`round_disputed`).

Follow one click: `gateway\.venv\Scripts\python.exe scripts\check_logs.py --request req_...` prints its lines from
every service; with `--password` it also checks that the test password, the model key, the internal secret and the
JWT secret are not in any log file.

## 5. What I never log

| Never | How it is kept out |
|---|---|
| Passwords (and the "again" copy) | any field whose name holds `password` is written as `[hidden]` (`NEVER_LOG`) |
| Session tokens, cookies, the Authorization header | `token`, `cookie`, `authorization` in `NEVER_LOG`; a JWT inside any value (`eyJ...`) is also replaced |
| API keys, the internal secret, the JWT secret | `api_key`, `key`, `secret` in `NEVER_LOG`; a model key inside a value (`sk-...`) is replaced |
| The email | `email` in `NEVER_LOG`; an address inside a value is replaced; the player is the Game ID; a rate-limit line names the limit, never the key it counted (which holds the email) |
| The secret answers | the killer and weapon, the quiz answer key (`killer`, `solution`, `correct` in `NEVER_LOG`); they are never put in a log line anyway |
| Full prompts and replies of ordinary traffic | `prompt` in `NEVER_LOG`, and every value is cut at 300 characters; prompts go to the trace tool only |
| The player's own text in the kitchen | `items_set_aside` writes how many items, not what was typed |

Tests prove it: `shared/tests/test_logs.py` (a field called password is hidden, a key inside a value is hidden),
`gateway/tests/test_logs.py` (signing up and in leaves no password, email, token or secret in the output), and each
game's `tests/test_logs.py` (no solution, no answer key, no prompt in the lines of a whole game).

## 6. Traces

Full prompts and replies go to **Arize Phoenix** (`shared/tracing.py`), never to the logs.

| Rule | How |
|---|---|
| One trace per click | each mystery move, each crew step of an order, each quiz round is one span; every model call inside is a child span with its full prompt and reply (OpenInference instrumentors for LangChain, CrewAI and Google ADK) |
| Linked to the logs | each span carries `request_id`, `user.id` (the Game ID) and `session.id` (the game), so a log line leads to its trace |
| Short retention | `PHOENIX_DEFAULT_RETENTION_POLICY_DAYS=7`: traces older than a week are deleted |
| Developers only | Phoenix listens on `127.0.0.1` only, sign-in is on (`PHOENIX_ENABLE_AUTH`), and the services send a system key (`PHOENIX_API_KEY`) |
| Off by default | no `PHOENIX_COLLECTOR_ENDPOINT`, no traces: tests and the checker's practice run send nothing |

Start it: `docker compose --profile traces up -d phoenix`, open http://127.0.0.1:6006, sign in as `admin@localhost`,
make a system key, put it in `.env` as `PHOENIX_API_KEY` with `PHOENIX_COLLECTOR_ENDPOINT=http://127.0.0.1:6006/v1/traces`,
and restart the games.

## 7. Housekeeping

| Item | Rule |
|---|---|
| Log files | rotate at midnight (UTC), keep `LOG_KEEP_DAYS` (7) old files, older ones are deleted by the rotation |
| Traces | deleted after 7 days by Phoenix's retention policy |
| Finished games in memory | the quiz and kitchen keep games in memory; a restart clears them (only the leaderboard result is kept, in Postgres). Before real players: a nightly sweep of games older than a day |
| Recorded model calls | the recorder keeps the newest 10,000 calls in memory, so a long-running service does not grow without end |
| Secrets | `.env` is never committed; before every push, search the history for keys (`git log -p \| findstr sk-`); a leaked key is revoked, not just deleted |
