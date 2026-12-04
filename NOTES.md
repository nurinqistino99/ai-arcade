# AI Arcade: my notes

After each phase I write a short summary here in my own words.
(Drafts written by Claude are marked "draft"; I read each one and rewrite it in my own words if needed.)

## Phase 0: Setup (draft)

I checked my tools (Python 3.12, Node 26 LTS, Docker, Git, VS Code) and created the `ai-arcade` repository on GitHub, which is public so the grader can read it.
I committed `.gitignore` before anything else, because once a file such as `.env` is committed it stays in the git history forever, even after it is deleted.
TODO (me): write what I decided about the old keys (revoke or keep) and why. Either way the key will only ever go in `.env`.

## Phase 1: Foundations (draft)

Think first: if each service read the model key its own way there would be three places to get it wrong, so `shared/arcade.py` is the one place that reads settings, and it stops with "X is not set. Add it to .env" when a required one is missing.
The practice model (`fake_model.py`) returns fixed answers with no network call, so tests are free, fast and give the same result every time; `LLM_PROVIDER` defaults to `fake` so the safe choice is the default.
`recorder.py` notes every model call (game, step, time, tokens, model, outcome, retries) in a list that the cost report will use in Stage 9.
Reused ideas: `get_llm()` from CrewAI_SupportDesk/crews.py and SupportDesk_Case1/graph.py (one function chooses the model from LLM_PROVIDER and LLM_MODEL); `PretendModel` from SupportDesk_Case1/evaluation/eval.py (a stand-in model for tests).
Tests: `shared/tests/test_foundations.py`, 20 passed. Run with `.venv\Scripts\python -m pytest`.

## Phase 2: Accounts (draft)

Think first: I keep only an Argon2 hash of each password (never the password), email and username are unique ignoring capitals (the database enforces it with `lower()` indexes, so two sign-ups at the same moment cannot both win), and sign-in and forgot-password never reveal whether an email has an account.
`accounts.py` checks in the handout's order (email, username, password rules, the two boxes match) and only then hashes and saves; sign-in checks a dummy hash when the email is unknown so both mistakes take the same time and give the same message.
Forgot password stores only the SHA-256 of a `token_urlsafe(32)` token with a 30-minute expiry; reset marks it used with one atomic UPDATE (so it works once) and adds 1 to `token_version`, which Stage 3 uses to end every old session.
Reused from SupportDesk_Case1/accounts.py: the DUMMY hash for equal timing, `token_urlsafe(32)` reset tokens stored only as a hash, constant-time comparison. Changed: scrypt to Argon2 (`argon2-cffi`); the advisory lock is replaced by the unique indexes and the atomic "used_at IS NULL" update.
The reset link puts the token after `#` (a URL fragment), which the browser never sends to a server, so it stays out of server logs.
Tests: `gateway/tests`, 56 passed on SQLite and on PostgreSQL in Docker. Run with `cd gateway; .venv\Scripts\python -m pytest`.
