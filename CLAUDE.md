# AI Arcade - project rules

- Read docs/STUDENT_BRIEF.md, docs/BACKEND_LOGIC_HANDOUT.pdf and docs/PLAN.md before changing anything.
- Follow the phases in docs/PLAN.md one at a time. Do not start a new phase until the current phase's "Done when" passes.
- The model writes words; Python code decides outcomes (who wins, scores, allergies, limits, timers).
- Keep the function and constant names in the handout's "Keep" column; the tests and the grader's checker call those names.
- Never read, write or commit .env. Use LLM_PROVIDER=fake for tests.
- Each service (gateway, mystery, kitchen, quiz) has its own .venv.
- Write pytest tests first, then the code. One stage at a time.
- I am a student and must be able to explain every line: after each change, explain in simple English what changed and why.


## Model agnostic (assessment requirement)

- No provider or model name is hard-coded. All model choices come from .env.
- One shared helper (shared/arcade.py) builds the model for each framework from LLM_PROVIDER and LLM_MODEL (LangChain init_chat_model, CrewAI LLM, ADK LiteLlm).
- Optional per-role overrides in .env, for example MODEL_QUIZ_PROFESSOR, MODEL_KITCHEN_CRITIC. If an override is empty, use the default LLM_MODEL.
- LLM_PROVIDER=fake must still work everywhere.
- The browser never sends or sees a model name or key; at most a choice ID that the server maps to a model.
- Show in a test that switching LLM_PROVIDER/LLM_MODEL in .env needs no code change.
- The cost report groups calls by model, with prices per model in .env.