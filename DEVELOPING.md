# Developing AI Arcade

This page is for people who want to **change the code**. To only play, see [README.md](README.md).
How the parts talk to each other is in [ARCHITECTURE.md](ARCHITECTURE.md).

## What you need first

| Tool | Version | Check with |
|---|---|---|
| Python | 3.12 (the `py` launcher on Windows) | `py -3.12 --version` |
| Node.js | current LTS (26) | `node --version` |
| Docker Desktop | any recent version, running | `docker compose version` |
| Git | any | `git --version` |

The scripts are PowerShell scripts for Windows. On Linux or macOS, use the Docker way (below), or run the same steps
by hand: they are short and every line has a comment.

## Set up (once)

```powershell
git clone https://github.com/<your-account>/Ai-arcade.git
cd Ai-arcade
copy .env.example .env
.\scripts\setup_all.ps1
```

- `copy .env.example .env` makes your own settings file. With the values left empty, the arcade uses the free
  **practice model** (`LLM_PROVIDER=fake`): no key, no cost, the same answers every time. To use a real model, fill in
  `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY` and the prices (`PRICE_INPUT_PER_M`, `PRICE_OUTPUT_PER_M`).
  `.env` is in `.gitignore`: **never commit it**.
- `setup_all.ps1` makes one virtual environment per Python service (`gateway`, `mystery`, `kitchen`, `quiz`, each
  with its own `.venv`), and installs the page's packages (`web/node_modules`). Run it again when a
  `requirements.txt` or `package-lock.json` changes.
- If Windows says "running scripts is disabled", run this once in the same window:
  `Set-ExecutionPolicy -Scope Process Bypass` (it lasts only for that window).

## Start and stop

```powershell
.\scripts\start_all.ps1          # games, gateway and page, each in its own window; waits until "Ready"
.\scripts\stop_all.ps1           # stops all of them (the Docker containers keep running)
```

Then open http://localhost:3100. `start_all.ps1` starts Postgres, Redis and Mailpit in Docker for you.

| What | Where |
|---|---|
| The page | http://localhost:3100 |
| The gateway's API documentation | http://127.0.0.1:8300/docs |
| Test mailbox (Forgot password mails) | http://localhost:8025 |
| HTTPS (needs `tools\caddy.exe` 2.11.9+, see [SECURITY.md](SECURITY.md)) | `.\scripts\start_all.ps1 -Https`, then https://localhost:8443 |
| Traces (full prompts, developers only) | `docker compose --profile traces up -d phoenix`, set `PHOENIX_COLLECTOR_ENDPOINT` in `.env`, then http://localhost:6006 |
| Logs | the windows, or set `LOG_DIR=logs` in `.env`; follow one click with `scripts\check_logs.py --recent` |

### The whole arcade in Docker (any operating system)

```powershell
.\scripts\stop_all.ps1                     # first, if the arcade is running on this computer (port 3100)
docker compose up -d --build --wait        # page, gateway, three games, Postgres, Redis
python scripts/smoke_test.py               # optional: sign up, play every game, sign out
docker compose down                        # stop (data stays); "down -v" also deletes the data
```

It uses the practice model unless your `.env` sets another `LLM_PROVIDER`. To force the practice model for one
run: `$env:LLM_PROVIDER="fake"; docker compose up -d --build --wait`. Only port 3100 is opened; the gateway, the
games and the database are reachable only inside Docker. The logs: `docker compose logs -f gateway`.

## Test

```powershell
.\scripts\test_all.ps1
```

It runs every service's tests (each in its own `.venv`), the shared and repository tests, the page's tests, and the
eval harness on the practice model. It ends with "Everything passed" or names what failed. Nothing in it calls a paid
model, and its eval results go to a temporary folder (so `evals/results/` keeps the last real run).

One part at a time:

```powershell
cd kitchen; .\.venv\Scripts\python.exe -m pytest -q; cd ..          # one service
.\gateway\.venv\Scripts\python.exe evals\run.py --model fake          # the eval harness
.\gateway\.venv\Scripts\python.exe evals\run.py --model real          # with the real model in .env (costs money, asks first)
.\gateway\.venv\Scripts\python.exe report.py --runs 20                # the cost and latency report (real model, asks first)
cd web; npm test; cd ..                                               # the page
```

## The player build (installers)

Players get installers from the Releases page; they need no Python, Node or Docker. How it works:

- `player/build.py` makes `dist/AI Arcade`: a portable Python (python-build-standalone), each service's libraries in
  its own folder (`libs/<service>`), the code without tests, the page built once with `nuxt generate`, and
  `player/launcher.py`. It refuses to finish if the bundle holds a `.env`, a database or anything that looks like a key.
- The gateway serves the page and its `/api` itself (`gateway/player.py`, the same rules as the Nuxt forwarder), with
  SQLite (`DATABASE_URL=sqlite:///...`) and rate limits in memory (`REDIS_URL=memory://`).
- `player/launcher.py` shows the first-run pop-up (model key with **Test key**; optional email and app password),
  keeps the player's settings and data in their own folder, starts everything on `127.0.0.1`, opens the browser,
  and stops everything when its window closes.
- `player/windows/ai-arcade.iss` (Inno Setup) and `player/linux/package.sh` (`.deb` and `.tar.gz`) wrap the bundle.

**Make a release** (GitHub Actions builds on Windows and on Linux, checks that each build plays on the practice
model, then attaches the installers to a Release):

1. Once: on GitHub, **Settings → Secrets and variables → Actions → Variables**, add `LLM_PROVIDER`, `LLM_MODEL`,
   `PRICE_INPUT_PER_M` and `PRICE_OUTPUT_PER_M` (the model the players will use). Never add a key: each player types
   their own.
2. `git tag v1.0.0` then `git push origin v1.0.0`. The **Player build** workflow on the Actions tab makes the Release.
   (**Run workflow** on that page builds and checks without making a Release.)

**Build on this computer** (Windows shown; takes about 20 minutes, most of it installing libraries):

```powershell
pip install uv                                    # once, in any Python
uv python install 3.12                            # a portable Python
$py = uv python find 3.12 --managed-python
$env:LLM_PROVIDER = "fake"; $env:LLM_MODEL = "fake"   # this test build uses the practice model
& $py player\build.py --python (Split-Path $py) --version 0.0.1
& "dist\AI Arcade\runtime\python.exe" "dist\AI Arcade\app\player\launcher.py" --practice --data "$env:TEMP\arcade-test"
```

`--data` keeps this test away from a real installation's data. Without `--practice` and `--data`, the launcher
behaves exactly as for a player.

## Folder map

| Folder or file | What is in it |
|---|---|
| `gateway/` | FastAPI gateway (8300): accounts, sign-in cookies (JWT), rate limits, leaderboards, and the only door to the games |
| `mystery/` | Midnight Mansion (8301), LangGraph. `data/` holds the case; the culprit is only in `solution.json` |
| `kitchen/` | Fridge Wars (8302), CrewAI. `rules.py` holds the allergy rules (code, not the model) |
| `quiz/` | Quiz Showdown (8303), Google ADK. `rules.py` holds the scoring and the timer |
| `web/` | The Nuxt 4 page (3100). `server/api/[...path].ts` passes allowed `/api/...` calls on to the gateway |
| `shared/` | Used by every Python service: settings and model choice (`arcade.py`), the practice model, logs, cost recorder, traces |
| `harness/` | The AI harness: input and output guards (`guard.py`) and the attack runner |
| `evals/` | Eval cases per game, the graders, `run.py`, and the last real results |
| `report.py`, `reports/` | The cost and latency report and its output |
| `tests/` | Tests for the repository as a whole (compose file, `arcade.json`, evals, report, log checker) |
| `scripts/` | Set up, start, stop, test, smoke test, log checker |
| `docker/`, `docker-compose.yml` | The images and the one-command system; `docker-compose.dev.yml` is for the start scripts |
| `player/` | The player build: launcher, bundle builder, Windows and Linux installer scripts |
| `.github/workflows/release.yml` | Builds, checks and publishes the installers when a version tag is pushed |
| `docs/` | The brief, the plan and the handout |

## Rules for collaborators

1. **Join**: fork the repository and open a pull request, or ask to be added as a collaborator.
2. **Work on a branch**, never push straight to `main`: `git switch -c my-change`.
3. **Write the test first**, then the code. Keep the function and constant names from the handout's "Keep" column:
   the tests and the grader's checker call those names.
4. **The model writes words; Python code decides outcomes** (who wins, scores, allergies, limits, timers). A model
   answer is never trusted to decide anything.
5. **No provider or model name in code.** Every model choice comes from `.env` through `shared/arcade.py`.
   Per-role choices use `MODEL_<ROLE>` (for example `MODEL_KITCHEN_CRITIC`); empty means "use `LLM_MODEL`".
6. **Before each pull request**: `.\scripts\test_all.ps1` must end with "Everything passed". If you changed a prompt
   or a game rule, also run `evals\run.py --model real` and commit the new `evals/results/<date>.json`.
7. **Never commit `.env`**, a key, a password or a database. Check with `git status` before every commit, and search
   the history before you push: `git log -p | findstr sk-` must find nothing. A leaked key must be revoked, not
   only deleted.
8. **Logs** never hold a password, token, key, email or prompt: use `logs.log_event`, which hides them.

## How to add a game

Say the new game is `riddle` on port 8304.

1. **The service**: make `riddle/` with `main.py`, `requirements.txt` and `tests/`, and run
   `.\scripts\setup_venv.ps1 -Service riddle`. Every route takes `player: str = Depends(from_gateway)` (from
   `shared/arcade.py`), so only the gateway can call it. Call `logs.watch(app, "riddle", from_gateway=True)` and
   `tracing.enable("riddle")`. Get the model with the helpers in `shared/arcade.py`, never by name. Put every rule
   that decides an outcome in code, with tests. A finished game puts a `report` in its answer (see `results.py`).
2. **The gateway**: add the game to `config.GAMES`, `proxy.SERVICES` (`RIDDLE_URL`), `proxy.ALLOWED_PATHS`,
   `proxy.NEW_GAME_PATHS`, a route in `main.py` like the other three, and its outcomes, points and ranking in
   `results.py`.
3. **The page**: add it to `web/app/utils/games.ts`, a page in `web/app/pages/games/`, and a composable.
4. **The checks**: `evals/cases/riddle.json` (20+ cases: normal, edge, attack) and a player in `evals/run.py`; the
   game's scenarios in `report.py`; its paths in `arcade.json`.
5. **Start and ship**: add it to `start_all.ps1`, `stop_all.ps1` and `docker-compose.yml` (copy the `quiz` service,
   change `SERVICE`, `PORT` and the health check), and to `ARCHITECTURE.md`.

## When something goes wrong

| What you see | What to do |
|---|---|
| "These ports are still in use" | `.\scripts\stop_all.ps1`, then start again |
| "failed to connect to the docker API" | Start Docker Desktop and wait until it says it is running |
| The page says "The arcade is not running right now" | The gateway is not running: look at the "AI Arcade: gateway" window |
| "X is not set. Add it to .env" | A required setting is missing; compare your `.env` with `.env.example` |
| A test fails only on your computer | Check `.env`: a price or model value that is not a number or name breaks the cost recorder |
