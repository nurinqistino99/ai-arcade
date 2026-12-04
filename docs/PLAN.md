# AI Arcade: Step-by-Step Build Plan

Last updated: 4 Dec 2026

## How to use this plan and AI

Build in the handout's order: backend and tests first, screens next, decoration last. Every phase below has four parts: **Build**, **Reuse** (from the earlier SupportDesk projects), **Prompt for Claude Code**, and **Done when**. Do not start a new phase until "Done when" passes.

Rules for working with AI (the handout says I must be able to explain every step):

1. **Answer the handout's "Think first" questions myself**, on paper, before asking AI to write code.
2. **One phase, one session, one branch.** Example: `git switch -c stage-2-accounts`. Merge only when the tests pass.
3. **Ask AI to write the tests first**, then the code. Run the tests myself and read the results.
4. **After each phase, ask AI to explain** every file line by line, then write a 3-sentence summary in my own words in `NOTES.md`.
5. **Never give AI the real keys.** Only I fill in `.env`. Use `LLM_PROVIDER=fake` almost all the time.
6. **Commit small and often.** If AI breaks something, `git restore` or `git revert` gets me back.
7. **Review what AI wrote.** Function names must match the handout's "Keep" column, because the tests and the checker call those names.

## Phase 0: Setup (day one)

Goal: the computer is ready, an empty repository exists on GitHub, and Claude Code knows the project rules.

**Build**

- [ ] Revoke and replace the keys that were inside the `.env` files of the old SupportDesk zips (OpenAI, Gmail app password, Langfuse)
- [ ] Install Python 3.11+, Node.js LTS, Docker Desktop, Git, VS Code and the Claude Code extension
- [ ] Create the GitHub repository `ai-arcade`, clone it, open it in VS Code
- [ ] Copy `STUDENT_BRIEF.md` and `BACKEND_LOGIC_HANDOUT.pdf` into `docs/` so Claude Code can read them
- [ ] Create `.gitignore` (`.env`, `.venv/`, `node_modules/`, `*.db`, `*.log`, `reports/`) and commit it **before** anything else
- [ ] Put `CLAUDE.md` in the repository root

**Target folder structure** (from the handout):

```
ai-arcade/
  shared/        arcade.py, fake_model.py, recorder.py, logs.py
  gateway/       FastAPI: accounts, JWT, limits, proxy, leaderboards   (port 8300)
  mystery/       LangGraph                                             (port 8301)
  kitchen/       CrewAI                                                (port 8302)
  quiz/          Google ADK                                            (port 8303)
  web/           Nuxt 4                                                (port 3100)
  harness/  evals/  reports/  docs/
  report.py  docker-compose.yml  Caddyfile  arcade.json  .env.example
```

Each service folder has its own `.venv` (brief requirement 1).

**Prompt for Claude Code**

> Read docs/ and CLAUDE.md. Do not write code yet. Explain the folder structure the handout asks for and list what I need to install on Windows.

**Done when:** `git status` is clean, `.env` is not in the repository, `python --version` shows 3.11+, `docker run hello-world` works.

## Phases 1-3: Foundations, accounts, sessions and limits (handout Stages 1-3)

This is 15% of the marks and the door to everything else. Finish it with full tests before touching any game.

### Phase 1: Foundations (Stage 1)

- **Build:** `shared/arcade.py` (read settings, stop if one is missing), `fake_model.py`, `recorder.py`, `.env.example`.
- **Reuse:** `get_llm()` from all three SupportDesk projects; the `PretendModel` idea from Case 1 `evaluation/eval.py`.
- **Prompt:** "Do handout Stage 1. Write pytest tests first: the fake model answers with no network call, and the program stops and names the setting when a required setting is missing."
- **Done when:** tests pass with `LLM_PROVIDER=fake`; `git status` does not show `.env`.

### Phase 2: Accounts (Stage 2)

- **Build:** `gateway/config.py`, `db.py`, `accounts.py`, `mailer.py`, `main.py`. PostgreSQL and Mailpit in Docker.
- **Reuse from Case 1 `accounts.py`:** the `DUMMY` hash for equal timing, `compare_digest`, reset tokens from `token_urlsafe(32)` stored only as a hash, advisory locks against simultaneous sign-ups.
- **Change:** scrypt to **Argon2** (`argon2-cffi`); password rules to 10-256 characters, not on the common list, not equal to the email or username; add `role` and `token_version` to `User` now.
- **Prompt:** "Follow Stage 2. Write a test for every row of brief table 4.1 first, then fill in check_username, check_password, register, login, request_reset, reset_password."
- **Done when:** the eight tests in Stage 2 "Done when" pass, including a stored value that starts with `$argon2`.

### Phase 3: JWT and rate limits (Stage 3)

- **Build:** `security.py` (15-minute access token, rotating refresh token, `jti`, `ver`), `limits.py` (Redis, 429 + `Retry-After`), daily model budget.
- **Reuse:** the ideas behind Case 1 `login_sessions` and `failed_logins`; the implementation moves to JWT and Redis.
- **Prompt:** "Follow Stage 3. Tests first: six wrong passwords, the sixth gets 429 with Retry-After; a tampered token is refused; a revoked token is refused; an expired token is refused."
- **Done when:** all the tests above pass, and a signed-out call to a game gets 401.

## Phases 4-6: The three games (handout Stages 4-6)

Each game is built and tested with the fake model, **with no screen**. Write the story and the rules on paper first.

### Phase 4: Midnight Mansion (LangGraph)

- **On paper first:** 5 suspects (what each knows, what each hides), 4 rooms, 6 clues, 1 killer, 1 weapon. Pick a "cozy" case suitable for all ages.
- **Build:** `data/case.json`, `data/solution.json`, `case_files/`, `case.py`, `case_search.py`, `graph.py`, `games.py`, `main.py`.
- **Reuse from Case 1 `graph.py`:** `TypedDict` + `Annotated[list, operator.add]`, the `add_node` loop, `interrupt()` and `Command(resume=...)`, the fallback when the model fails.
- **New:** a router at START; a **persistent** checkpointer (`SqliteSaver` or `PostgresSaver`, not `InMemorySaver`); word-by-word streaming.
- **Prompt:** "Follow Stage 4. Tests first: a full game ending in a correct accusation; a wrong accusation is recorded; the killer's name is in no prompt; restart the service and the game continues."
- **Done when:** all tests pass, and I can explain in one sentence why a suspect's confession cannot change the verdict.

### Phase 5: Fridge Wars (CrewAI)

- **On paper first:** the job of each of the four team members and the shape of each one's output.
- **Build:** `rules.py`, `models.py`, `llm.py`, `crew.py`, `flow.py`, `jobs.py`, `main.py`.
- **Reuse from CrewAI SupportDesk:** `Flow` with `@start`/`@listen`/`@router`, `Agent(role, goal, backstory, allow_delegation=False)`, `output_pydantic` + the `model_validate_json` fallback, the `\b` regex from `risk_check`.
- **New:** a `redo` loop capped at 2; the critic **never** sees the player's text; one job per player.
- **Prompt:** "Follow Stage 5. Tests first for rules.py with no model: an allergen is caught even when the model forgets it, 'eggplant' is not 'egg', 'coconut milk' is not dairy."
- **Done when:** the five Stage 5 checks pass, including exactly two redos and a second job being refused.

### Phase 6: Quiz Showdown (Google ADK)

- **Build:** `rules.py`, `models.py`, `llm.py`, `quiz_agents/agent.py`, `engine.py`, `main.py`.
- **Reuse from google SupportDesk:** `LlmAgent(output_schema, output_key, include_contents="none")`, the folder layout with `root_agent` for `adk web`.
- **New:** a parallel panel with `JoinNode`; code strips the answer key; a server-side timer; a different temperature per agent.
- **Prompt:** "Follow Stage 6. Tests first: shuffled() run 1000 times spreads the correct answer; a late answer scores 0; the key is not in any contestant's input."
- **Done when:** a 5-round game ends with a correct scoreboard; the leak exercise (give contestants the writer's session) is done and undone.

## Phases 7-11: Gateway, leaderboards, real model, HTTPS and Nuxt

After these phases, all three games can be played from one page.

### Phase 7: The gateway joins everything (Stage 7)

- **Build:** `gateway/proxy.py` (`ALLOWED_PATHS`, `forward`), `from_gateway` in `shared/arcade.py`, one route per game, health checks.
- **Done when:** calling a game directly without the internal secret gets 403; stopping one game does not affect the other two.

### Phase 8: Leaderboards (Stage 7, `results.py`)

- **Build:** the `Result` table with a unique `game_ref`, `record_result`, `board`, `GET /leaderboard/{game}` with a 30-second cache.
- **Done when:** three separate boards; a fake score from the page is refused; deleting an account removes the player from every board.

### Phase 9: Connect the real model

- **Build:** fill in `.env` myself (not AI); play one full game of each.
- **Done when:** all three games complete with the real model.

### Phase 10: Private traffic (brief 4.4)

- **Build:** a `Caddyfile` for Caddy **2.11.9 or newer**, `reverse_proxy` only; redirect HTTP to HTTPS; HSTS; `Secure`, `HttpOnly`, `SameSite` cookies; `Cache-Control: no-store`; a test that scans every response for secrets.
- **Reuse:** the idea behind Case 1 `make_cert.py`.
- **Done when:** two Wireshark captures (HTTP: password readable; HTTPS: not readable) are saved for `SECURITY.md`.

### Phase 11: Nuxt 4 frontend (working version first)

- **Build:** `/login`, `/` (picker), `/games/mystery`, `/games/kitchen`, `/games/quiz`, `/games/<game>/leaderboard`, `server/api/` forwarding to the gateway, a route guard, one composable per game, slow/busy/failed messages that read `Retry-After`.
- **Rules:** the page never decides a score; secrets never reach the browser.
- **Done when:** I can register, sign in, play all three games, and return to the picker without being signed out.
- **Decoration (Arcadia World, avatars, Cooking Dash-style kitchen) waits for Phase 17**, after every requirement passes.

## Phases 12-17: Harness, report, evals, logs, hand-in and decoration

These phases are half the marks (harness 15%, report 10%, evals 10%, two builds 15%), and the checker reads their files automatically.

### Phase 12: AI harness (Stage 8)

- **Build:** `harness/guard.py` (`clean_input`, `validate`, `within_budget`, `never_in`) and `HARNESS.md` with every cell filled; one attack per game, with results before and after the fix.
- **Reuse:** `Watched` from Case 1 `evaluation/eval.py` (records every prompt) to test `never_in`; `redaction.py` as an example of cleaning input.

### Phase 13: Cost and latency report (Stage 9)

- **Build:** `report.py` with prices read from `.env`, 1 warm-up + 20 runs per game, a "Continue? (y/n)" prompt, a spending limit. Output to `reports/cost_report_<date>.md`, `.csv` and `summary.json`, with CSV columns **exactly** as in brief 10.1.
- **Test first** with 2 fake-model runs, then do the 20 real runs. Then make one cost-saving change and run again.
- **Note:** the brief says to put `reports/` in `.gitignore`, but the checker wants the report files in the repository. Ask the lecturer; one option is to ignore `reports/*` except the final report files.

### Phase 14: Evaluation harness (Stage 10)

- **Build:** `evals/cases/<game>.json` (20+ cases per game, with `id`, `kind`, `must`), `graders.py`, `run.py --model fake|real` that exits with code 0 only when everything passes, `evals/results/<date>.json`.
- **Reuse:** the `eval_questions.json` format from Case 1. **Lesson:** this time make sure the eval actually runs.
- **Done when:** I deliberately put the killer's name into a prompt, watch the eval fail, fix it, and watch it pass.

### Phase 15: Logs and traces (Stage 11)

- **Build:** `shared/logs.py` (one JSON object per line, the same request ID across services, `NEVER_LOG`), traces in Langfuse or Phoenix.
- **Reuse:** SupportDesk `tracing.py`, almost as it is.
- **Write:** `PRODUCTION.md`.

### Phase 16: Hand-in

- [ ] `docker-compose.yml`: the whole system with `LLM_PROVIDER=fake`, the page on port 3100, no privileged containers
- [ ] `arcade.json` in the repository root with my real paths
- [ ] Developer build: setup and start scripts, `DEVELOPING.md`, `ARCHITECTURE.md` (including the path of one click and the failure path)
- [ ] Player build: bundled Python (for example PyInstaller per service), statically built Nuxt, a launcher that opens the browser, a first-run pop-up for the key, SQLite and in-memory limits; Windows and Linux installers built by GitHub Actions when a version tag is pushed
- [ ] `README.md`, `SECURITY.md` (including `pip-audit`, `npm audit`, the Caddy security advisories)
- [ ] `git log -p | findstr sk-` finds nothing
- [ ] Clone into an empty folder and follow `DEVELOPING.md` word for word

### Phase 17: Decoration (if time allows)

3D Arcadia World (TresJS, lazy-loaded, with a 2D version), Avatar Studio, a four-station Cooking Dash-style kitchen, a quiz stage. Decoration changes only what is shown, never the rules.

## Suggested schedule and final checks

This schedule assumes about 7 weeks. Adjust it to the real deadline.

| Week | Phases | Marks covered |
| --- | --- | --- |
| 1 | 0, 1, 2 | Accounts (15%) |
| 2 | 3, 4 | Accounts, games (20%) |
| 3 | 5, 6 | Games |
| 4 | 7, 8, 9, 10 | Leaderboards, HTTPS (5%) |
| 5 | 11, 12 | Nuxt (10%), harness (15%) |
| 6 | 13, 14, 15 | Report (10%), evals (10%), logs |
| 7 | 16, 17 | Two builds and documents (15%), decoration |

**Before handing in** (brief section 10, "Check before you submit"):

- [ ] Open the repository in a private window with no sign-in; every file is visible
- [ ] `python evals/run.py --model fake` exits with code 0
- [ ] `docker compose up` with `LLM_PROVIDER=fake` and the page opens on port 3100
- [ ] Install the Player build on a computer with no Python, Node or Docker
- [ ] Clone the Developer build into an empty folder and follow `DEVELOPING.md`
- [ ] No `.env` or key anywhere in the git history
- [ ] I can explain every file in my own words
