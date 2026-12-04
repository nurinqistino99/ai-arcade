# Frontend redesign: decisions (for Phase 17)

The full design prompt ("AI ARCADE: Complete Frontend Master Prompt") and docs/UI_BRIEF.md describe the redesign.
My decisions, made on 2026-12-04:

1. **When:** after Phases 12-16, as Phase 17 "Decoration", following docs/PLAN.md. Phase 11 (the working website) must pass first.
2. **Avatar saving:** on this device only (browser storage), with a small note on the Avatar Studio saying so. No backend change.
3. **Small backend additions allowed (tests first, no game rule changes):**
   - Mystery: each found clue also says which room it came from (a public fact once found), for the evidence board.
   - Mystery: the public case also sends each suspect's speaking style (`voice`). Never `hides` or `knows`, never the solution.
   - Gateway: `GET /me/results` with my games played and finished per game, from the existing results table.

Already in place (no work needed for the prompt's "model agnostic" section): `shared/arcade.py` builds every model from `.env`
(LangChain, CrewAI, ADK LiteLlm), per-role overrides, the practice model, and `test_model_switch` tests.
Not built: an automatic fallback provider (optional in the prompt; a failed model call gives a clear error instead).
Settings page can use routes that already exist: change password, change username, sign out everywhere, delete account.
