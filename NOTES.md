# AI Arcade: my notes

After each phase I write a short summary here in my own words.
(Drafts written by Claude are marked "draft"; I read each one and rewrite it in my own words if needed.)

## Phase 0: Setup (draft)

I checked my tools (Python 3.12, Node 26 LTS, Docker, Git, VS Code) and created the `ai-arcade` repository on GitHub, which is public so the grader can read it.
I committed `.gitignore` before anything else, because once a file such as `.env` is committed it stays in the git history forever, even after it is deleted.
I kept my existing model key because the old SupportDesk zips were never shared; I will set a spending limit on my account, and the key will only ever go in `.env`.
