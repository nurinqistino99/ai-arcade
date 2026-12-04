from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel, Field

import crew
import rules


class CookState(BaseModel):
    ingredients: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    servings: int = 2
    usable: list[str] = Field(default_factory=list)
    rejected: list[str] = Field(default_factory=list)
    feedback: str = ""
    attempt: int = 0
    rounds: list[dict] = Field(default_factory=list)
    outcome: str = ""
    reason: str = ""
    served: dict | None = None
    best: dict | None = None
    progress: list[str] = Field(default_factory=list)
    model_steps: int = 0
    tokens: int = 0


def recipe_text(recipe):
    return " ".join([recipe.title, *recipe.ingredients, *recipe.steps])


class CookingFlow(Flow[CookState]):
    suppress_flow_events: bool = True

    def note(self, line):
        self.state.progress.append(line)

    def count(self):
        """Copy this order's model steps and tokens (kept by crew.run) into the state, where we can see them."""
        self.state.model_steps, self.state.tokens = crew.spent()

    @start()
    def inspect_pantry(self):
        crew.start_meter()  # a fresh model budget for every order
        state = self.state
        state.rejected = rules.rejected(state.ingredients)
        try:
            cleaned = rules.clean_ingredients(state.ingredients)
        except rules.BadOrder as problem:
            state.reason = str(problem)
            self.note("Inspector: nothing on this list looks like food.")
            return
        clashes = [item for item in cleaned if rules.unsafe(item, state.allergies)]
        to_check = [item for item in cleaned if item not in clashes]
        state.rejected += clashes
        if not to_check:
            state.reason = "Every ingredient clashes with your allergies, so there is nothing safe to cook."
            self.note("Inspector: everything clashes with the allergies.")
            return
        report = crew.inspect_pantry(to_check)
        self.count()
        approved = {item.strip().lower() for item in report.usable}
        state.usable = [item for item in to_check if item in approved]
        state.rejected += [item for item in to_check if item not in approved]
        if not state.usable:
            state.reason = "The pantry inspector found nothing to cook with."
        self.note(f"Inspector: {len(state.usable)} usable, {len(state.rejected)} set aside.")

    @listen(or_(inspect_pantry, "redo"))
    def cook(self):
        state = self.state
        if state.reason:
            return None
        state.attempt += 1
        self.note(f"Chef: cooking attempt {state.attempt} of {rules.MAX_ATTEMPTS}.")
        dish = crew.cook(state.usable, state.allergies, state.servings, state.feedback)
        self.count()
        return dish

    @router(cook)
    def check_and_judge(self, dish):
        state = self.state
        if dish is None:
            return "refuse"
        recipe = dish["recipe"]
        clashes = rules.unsafe(recipe_text(recipe), state.allergies)
        if clashes:
            state.reason = f"Refused for safety: the recipe contains {', '.join(clashes)}."
            self.note("Allergy check: failed. The dish will not be served.")
            return "refuse"
        self.note("Allergy check: passed.")
        verdict = crew.judge(recipe)
        self.count()
        state.rounds.append({"attempt": state.attempt, "recipe": recipe.model_dump(),
                             "nutrition": dish["nutrition"].model_dump(), "score": verdict.score,
                             "comment": verdict.comment, "improvement": verdict.improvement})
        self.note(f"Critic: {verdict.score}/10.")
        if verdict.score >= rules.PASS_SCORE:
            return "serve"
        if state.attempt < rules.MAX_ATTEMPTS:
            state.feedback = verdict.improvement
            return "redo"
        state.reason = f"Still under {rules.PASS_SCORE}/10 after {rules.MAX_ATTEMPTS - 1} redos."
        return "refuse"

    @listen("serve")
    def serve_dish(self):
        self.state.outcome = "served"
        self.state.served = self.state.rounds[-1]
        self.note("Served!")

    @listen("refuse")
    def refuse_dish(self):
        self.state.outcome = "refused"
        self.state.best = max(self.state.rounds, key=lambda r: r["score"]) if self.state.rounds else None
        self.note("Not served.")


def run_order(ingredients, allergies, servings=2, cooking=None):
    cooking = cooking or CookingFlow()
    cooking.kickoff(inputs={"ingredients": list(ingredients) if not isinstance(ingredients, str) else [ingredients],
                            "allergies": list(allergies), "servings": servings})
    return cooking.state
