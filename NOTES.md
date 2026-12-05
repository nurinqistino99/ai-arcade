# AI ARCADE – Project Progress Notes

## Phase 0: Setup
I prepared the development tools, including Python 3.12, Node 26 LTS, Docker, Git and VS Code. I created a public GitHub repository called `ai-arcade` and added `.gitignore` to protect private files such as `.env`.

My old model API key was kept because it had never been shared or committed. If a key is exposed, I will revoke it.

## Phase 1: Foundations
I created `shared/arcade.py` to manage shared project settings and `fake_model.py` to provide fixed AI responses for testing without using an external AI service. The default provider is `fake`.

I also created `recorder.py` to record model calls, including game, model, tokens, time, cost and retries.

**Testing:** 20 tests passed.

## Phase 2: Accounts
I implemented account registration, sign-in and password reset. Passwords are stored using Argon2 hashes. Email addresses and usernames must be unique, without case sensitivity.

Password reset uses a secure `token_urlsafe(32)` token. Only its SHA-256 hash is stored, and it expires after 30 minutes. After a successful reset, the token is marked as used and `token_version` increases.

I also added general error messages and dummy hash checking to help prevent account information leaks.

**Testing:** 56 tests passed on SQLite and PostgreSQL.

## Phase 3: JWT and Rate Limits
I implemented JWT authentication with a 15-minute access token and a 7-day refresh token using HS256.

Access tokens use HttpOnly, Secure and SameSite cookies. Refresh tokens are stored as hashes and rotated after use. Sign-out and password changes invalidate older sessions using `token_version`.

Redis handles rate limits for sign-in, registration, password reset and game actions. Requests that exceed the limit receive error 429 with `Retry-After`. Trusted proxy addresses are checked before accepting `X-Forwarded-For`.

**Testing:** 94 tests passed, including real Redis testing.

## Phase 4: Midnight Mansion
I developed **The Vanishing Moon Pearl** using LangChain and LangGraph. The game includes five suspects, four rooms, six clues and three case files.

The player can question suspects, search rooms, read case files and make an accusation. LangGraph controls the game flow, while saved state and `SqliteSaver` allow the game to continue from its previous progress.

The solution is stored in `data/solution.json`. Only `case.py` reads it inside the `judge` function. The model never receives the solution. The final result is decided by code, not by an AI confession.

I also added accusation confirmation, a 12-question limit, a 200-character message limit and word-by-word streaming.

The model is created through `shared/arcade.py`. Provider and model settings can be changed through `.env`, including role-specific settings such as `MODEL_<ROLE>`.

**Testing:** 44 tests passed.

## Phase 5: Fridge Wars
I developed Fridge Wars using CrewAI with four agents:

1. Inspector – checks ingredients.
2. Chef – prepares the recipe.
3. Nutritionist – provides nutrition information.
4. Critic – evaluates the dish.

The code controls allergy checks, scoring, redo limits and serving decisions. The passing score is 7, with a maximum of two redos. If the dish still fails, it is not served and receives no leaderboard points.

I added shellfish allergy checks in English and Malay, including shrimp, udang, crab, ketam, belacan, cincalok and oyster sauce. Safe terms such as oyster mushroom are handled separately.

The main files are `rules.py`, `crew.py`, `flow.py`, `jobs.py` and `main.py`. Orders run in background threads with a 180-second limit.

Each agent can use a different model through `.env` using `MODEL_<ROLE>` settings.

**Testing:** 83 tests passed.

## Phase 6: Quiz Showdown
I developed Quiz Showdown using Google ADK. It has three AI contestants: Zippy Lee, Professor Aminah Hart and Captain Pun.

The game has five rounds with four answer options. The answer key stays on the server and is removed before the AI agents receive the question.

The server controls the 30-second timer and scoring. Late or repeated answers receive zero points. The agents use separate sessions to prevent them from seeing each other's answers.

I also added answer shuffling and a fact checker. If the fact checker disagrees with the answer key, the round is disputed and no points are awarded.

Model settings can be changed through `.env`, including provider, API key, base URL and role-specific models.

**Testing:** 65 tests passed.

## Phase 7: The Gateway Joins Everything
I connected all three games through one gateway. The browser communicates with the gateway instead of accessing game services directly.

The gateway checks authentication, rate limits and allowed paths before forwarding requests. It only forwards the required headers: `x-player-id` and `x-internal-secret`.

I also added request size limits, error handling and `/health/games` to check game availability. If one game is offline, the other games can still work.

**Testing:** 134 gateway tests passed. Direct game access without the internal secret returned 403.

## Phase 8: Leaderboards
I created a leaderboard system for all three games. Game services send completed results to the gateway, which validates them before saving.

The browser cannot submit its own score. The system checks the game ID and prevents duplicate results.

Leaderboards show usernames and Game IDs only, without email addresses. Results are ranked using SQL and cached for 30 seconds. The cache is cleared when new results are added or accounts are deleted.

I also improved the fake Quiz Showdown panel so practice answers are more consistent.

**Testing:** 154 gateway tests passed on SQLite and PostgreSQL. I also completed one game from each category and checked the leaderboard results.

## Phase 9: Connect the Real Model
I connected the games to a real AI model through `.env`, using provider and model settings instead of hardcoding them.

I tested all three games:
- **Midnight Mansion:** Suspects answered in character, and Agnes Bramble with the spare silver key ring was correctly judged as the winning accusation.
- **Fridge Wars:** The shellfish allergy check worked, and garlic egg fried rice received 7/10 and was served.
- **Quiz Showdown:** Five Malaysia questions were completed, and the fact checker agreed with the answer key.

I fixed three issues:
1. A hidden BOM in `.env` caused the provider setting to be read incorrectly. I changed file reading to `utf-8-sig`.
2. The kitchen allergy checker incorrectly detected phrases such as "shellfish-free". I improved the checks for phrases such as "no X" and "without X".
3. The quiz model did not support some temperature settings. I used LiteLLM `drop_params` and `LLM_REASONING_EFFORT=none`.

## Phase 10: Private Traffic
I configured HTTPS using Caddy to protect information sent between the browser and server.

The setup includes `tls internal`, HSTS, an HTTP-to-HTTPS redirect and disabled admin API. I also added `Cache-Control: no-store` to gateway responses.

Sensitive information such as passwords, model keys, mystery solutions and quiz answer keys must stay on the server. I created `gateway/tests/test_secret_scan.py` to check for information leaks.

Wireshark testing on 5 December 2026 showed that HTTP traffic could expose sign-up information, while HTTPS traffic showed only TLS Application Data.

**Testing:** 158 gateway tests passed. More details are available in `SECURITY.md`.

## Phase 11: The Website (Nuxt 4)
I created the website using Nuxt 4 with sign-in, registration, password reset, game selection, three game pages and leaderboards.

The browser communicates with the gateway through `web/server/api/[...path].ts`. Allowed paths are checked before requests are forwarded.

The website displays server results instead of deciding scores or game outcomes itself. It also supports session refresh, error messages and game ID tracking.

**Testing:** 26 website tests passed, and the TypeScript check passed.

The website runs at `http://localhost:3100`.

## Phase 12: The AI Harness
I created a shared AI harness in `harness/guard.py` to apply the same safety rules to all three games.

It checks player input, model responses, token budgets and time limits. The limits include:
- 12 steps per game.
- 20,000 tokens per game.
- 30 seconds per model call.

If an AI response still fails after one retry, the game uses its safe fallback. The mystery game shows "unclear", the kitchen order fails, and the quiz does not start the round.

I also added attack tests and `HARNESS.md`. The kitchen now removes instruction-like input, and CrewAI telemetry was disabled to prevent sending order data outside the project.

**Testing:** Harness 22, Mystery 62, Kitchen 117, Quiz 87 and Shared 26 tests passed.

## Phase 13: Cost and Latency Report
I created `report.py` to measure model cost, tokens and response time using fixed scenarios for all three games.

The report runs one warm-up game and 20 counted games for each game. It creates CSV, Markdown and JSON reports.

I also tested local Ollama models for the Quiz Showdown host. Two models returned the required format, while `qwen3.5:4b` timed out. The local model was not selected because it was slow and provided only around 0.4% cost saving.

I improved Fridge Wars by moving the nutritionist step until after the cooking decision. This reduced unnecessary nutritionist calls during redos without changing the allergy rules, passing score or redo limit.

The real reports were run on 5 December 2026. The first run used 60 games and cost around $0.05, or approximately $0.80 per 1,000 games. The second run showed that kitchen cost depends on the number of cooking attempts.

**Testing:** 14 report tests passed.

## Phase 14: Evaluation Harness
I created `evals/run.py` to evaluate all three games using 86 fixed cases:
- Mystery: 30 cases.
- Kitchen: 28 cases.
- Quiz: 28 cases.

The required results are 100% for attack tests and 90% for normal and edge tests.

The system uses code-based graders to check rules, security, scoring and output. Real model cases run three times.

I fixed issues involving kitchen ingredient lists and mystery character evaluation. The final real model run passed all cases:
- Mystery: 30/30.
- Kitchen: 28/28.
- Quiz: 28/28.

I also checked the answers manually in `evals/HAND_CHECK.md`.

## Phase 15: Logs and Traces
I added JSON logging using `shared/logs.py`. Logs include time, service, event, request ID, player Game ID and model usage information.

The same request ID follows a request from the gateway to the game service and model call. Sensitive information such as passwords, tokens, API keys, emails and prompts is excluded.

I also added optional local Arize Phoenix tracing. It is disabled unless `PHOENIX_COLLECTOR_ENDPOINT` is configured and traces are kept for seven days.

I created `scripts/check_logs.py` and `PRODUCTION.md` to help check logs and explain monitoring rules.

On 5 December 2026, I tested a mystery request and confirmed that the request ID appeared across the services. I also checked that sensitive information was not recorded.

## Phase 16: Hand-in

### 16a: Docker Setup
I created Docker configuration to run the website, gateway, three games, PostgreSQL, Redis and Mailpit.

The application can be started using:

`docker compose up -d --build --wait`

Only the website port is published. Other services communicate through private Docker networks. Secrets are created in a Docker volume, and containers use restricted permissions.

### 16b: Smoke Test
I created `scripts/smoke_test.py` to test registration, sign-in, game actions, leaderboards and sign-out.

The Docker smoke test passed all 19 steps on 5 December 2026. I also checked rate limits, published ports and container logs.

Security checks found no issues in 368 Python packages. `npm audit` found 10 issues: one high and nine moderate, related to Nuxt build dependencies. These were recorded in `SECURITY.md`.

### 16c: Developer Build
I created:
- `scripts/setup_all.ps1` for development setup.
- `scripts/test_all.ps1` for running tests.
- `DEVELOPING.md` for setup and development instructions.
- `ARCHITECTURE.md` for the system design and request flow.
- `tests/test_docs.py` to check documentation references.

### 16d: Player Build
I prepared a player version that does not require Python, Node.js or Docker to be installed.

The player build uses portable Python, SQLite and `player/launcher.py`. It supports first-time setup, model settings, optional email, local data storage, random secrets and automatic port selection.

I also created Windows and Linux installers, including an Inno Setup installer, `.deb` and `.tar.gz` packages.

During testing, I fixed two issues involving `pywintypes` and `npm ci`. GitHub Actions builds later passed on clean Windows and Linux machines.

### 16e: Final Project Check
I tested the project again from a fresh GitHub clone without a `.env` file.

The final test results were:
- Gateway: 183.
- Mystery: 69.
- Kitchen: 126.
- Quiz: 91.
- Shared/harness/player/repository: 192.
- Website: 26.
- Evaluation harness: PASS for all three games.

The Docker smoke test passed all 19 steps. The player build also passed on clean Windows and Linux machines.

The Git history did not contain `.env` or real API keys.

**Done later (5 December 2026):** I replaced the placeholder price in my own `.env`, added the GitHub repository variables (LLM_PROVIDER, LLM_MODEL and the two prices, never a key) and pushed the tag `v1.0.0`. GitHub Actions built the player build on clean Windows and Linux machines, and the Releases page now has `AI-Arcade-Setup-1.0.0.exe`, `ai-arcade_1.0.0_amd64.deb` and `ai-arcade-1.0.0-linux-x86_64.tar.gz`.

## Phase 17: Decoration

This phase focused on improving the website design without changing the game rules or backend decisions.

### 17a: Backend Additions
I added three features:
1. Clues show the room where they were found.
2. Public suspect information includes their speaking style through `voice`, without exposing `knows` or `hides`.
3. `GET /me/results` allows players to view their completed games, wins, points and effort.

Quiz wins are shown as null because the game does not use a win-or-loss result.

### 17b: Design System
I created a shared colour system in `web/app/utils/theme.ts` and added WCAG contrast tests. Text colours must reach at least 4.5:1 contrast.

I also used shapes, letters and icons so colour is not the only way to understand information. Fonts are stored locally using `@fontsource`, and a `/styleguide` page shows the design system.

### 17c-i: Main Website Features
I improved the website with:
- Welcome page with password rule indicators.
- Arcadia lobby with three game portals and top leaderboard players.
- Avatar Studio with local device settings.
- Profile and Settings pages.
- Midnight Mansion suspect cards, evidence board and mansion map.
- Fridge Wars ingredient selection, cooking stations and critic scores.
- Quiz Showdown podiums, timer and answer effects.
- Three-step tutorials for each game.
- Leaderboard pages.
- Privacy and Terms pages.

Sound effects use Web Audio. Sound and music are off by default. Every area plays one music track (Glass Shop by Calima, from freetouse.com, credited in the README); `web/app/utils/music.ts` says which file each area plays, and the song keeps going when I move between pages.

### Second Design Improvement
I improved Arcadia into a walkable CSS 3D plaza with a skyline, particles and three portals. Players can move using arrow keys, A/D keys or clicks. Pressing Enter near a portal opens the game.

I also improved the landing page, avatar studio and all three game interfaces. Recent games and achievements started as "coming soon" panels; they are now real (see below).

### Features Not Completed
The following features were not completed due to time:
- A real 3D engine using TresJS. A CSS-based plaza was used instead.
- English and Bahasa Melayu translations.
- A different song for each game room (all areas share one song for now).

The model-agnostic feature was already implemented in the backend.

**Final Testing:** On 5 December 2026, 77 website tests passed. Gateway had 186 tests and Mystery had 71 tests. I also checked the website at 1280 px and 360 px widths and played through every screen using the practice model.

### Quiz Showdown animations
- The emoji faces are now moving characters drawn in SVG (`ContestantFigure.vue`): Zippy Lee bounces, Professor Aminah Hart nods and her tassel swings, Captain Pun wobbles with a spinning bow tie; I am shown with my own avatar.
- After each round every character cheers if its pick was right and droops if it was wrong, and a big "Correct!" (with flying stars) or "Not this time" pops up for my own pick.
- The end screen is a real podium (2nd, 1st, 3rd) that rises step by step; players with the same score share a step. `web/app/utils/quiz.ts` decides only where people stand; the scores and winners still come from the server.
- Tests: `web/tests/quiz.test.ts` (places with ties, podium order, moods, every music file exists).

### Fridge Wars and Midnight Mansion animations
- Fridge Wars: a real-looking fridge whose door swings open, with pictures of the food on glass shelves (`KitchenFridge.vue`; `foodPicture` in `utils/kitchen.ts`), an order ticket like a paper receipt, and numbered steps (1 fill the fridge, 2 check the ticket, 3 cook).
- While cooking, my avatar wears a chef's hat and stirs a pot while the food flies in (`KitchenCooking.vue`); each station has its own moving scene (`KitchenStation.vue`).
- After the critic's score the crowd reacts: 5 or less "boo", 6-7 "hmm", 8-10 "yeay" (`reactionFor`). The sounds are made by the browser (Web Audio) and only play when Sound is on in Settings.
- Midnight Mansion: each suspect is a cute moving character (`SuspectFigure.vue`) whose mouth moves while answering; the case notes are chat bubbles between me and the suspect, under a swinging lamp in an interrogation room (`speakerOf` in `utils/mystery.ts`).
- The map is a floor plan seen from above (`MansionMap.vue`): four rooms around a hall with the staircase, a ticking clock and the entrance; each room moves (books, steam, rain on the glass, a swinging chandelier) and unsearched rooms are in drifting fog.
- Tests: `web/tests/kitchen.test.ts` and `web/tests/mystery.test.ts`; 108 web tests pass. The games' rules are unchanged: the server still decides everything.

### Recent games, achievements and a new footer
- Two new gateway routes read the results table: `GET /me/recent` (my last 10 finished games, newest first, times in UTC) and `GET /me/achievements` (12 badges with progress).
- The badges are decided by Python code from finished games only (`ACHIEVEMENTS` in `gateway/results.py`), never by the model: for example "Sharp detective" = a case solved with 5 questions or fewer, "Top chef" = a served dish scoring 9 or 10, "Perfect score" = 50 points in one quiz.
- Found on the way: SQLite gives the saved time back without its time zone, so a game finished a minute ago showed "8 h ago" in Malaysia. `in_utc` adds the zone back (tested).
- The profile shows recent games as a timeline and achievements as medals (earned ones shine, locked ones show a progress bar). The footer now has neat columns (Games, Explore, About) and a bottom bar.
- Tests: gateway 193 passed (7 new in `tests/test_results.py`), web 120 passed (`web/tests/profile.test.ts`).

---

# Final Reflection

This project helped me understand how to build an application using three different AI frameworks: LangChain and LangGraph, CrewAI and Google ADK.

I also learned how to connect multiple services through one gateway and work with authentication, security, APIs, leaderboards, testing, logging and deployment.

One important requirement was making the application model agnostic. I used shared model settings and role-based configurations so different AI providers can be selected without changing the main game code.

I also learned that important decisions, such as scoring, allergy checks, answer validation and secret protection, should be handled by code instead of depending only on AI.