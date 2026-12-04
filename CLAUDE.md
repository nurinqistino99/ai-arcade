# AI Arcade - project rules

- Read docs/STUDENT_BRIEF.md, docs/BACKEND_LOGIC_HANDOUT.pdf and docs/PLAN.md before changing anything.
- Follow the phases in docs/PLAN.md one at a time. Do not start a new phase until the current phase's "Done when" passes.
- The model writes words; Python code decides outcomes (who wins, scores, allergies, limits, timers).
- Keep the function and constant names in the handout's "Keep" column; the tests and the grader's checker call those names.
- Never read, write or commit .env. Use LLM_PROVIDER=fake for tests.
- Each service (gateway, mystery, kitchen, quiz) has its own .venv.
- Write pytest tests first, then the code. One stage at a time.
- I am a student and must be able to explain every line: after each change, explain in simple English what changed and why.
