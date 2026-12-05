from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel, Field

import crew
import logs
import rules
from models import Recipe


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
    request_id: str | None = None  # the click that started the order: every log line of the order carries it
    player: str | None = None


def recipe_text(recipe):
    return " ".join([recipe.title, *recipe.ingredients, *recipe.steps])


class CookingFlow(Flow[CookState]):
    suppress_flow_events: bool = True

    def note(self, line):
        self.state.progress.append(line)

    def log(self, level, event, **fields):
        """A log line for this order. CrewAI runs steps on other threads, so the request ID comes from the state."""
        logs.log_event(level, event, self.state.request_id, player=self.state.player, game="kitchen", **fields)

    def add_nutrition(self, dish):
        """The nutritionist works once, on the dish the player will see, after code has decided."""
        with crew.metered(self.state):
            dish["nutrition"] = crew.nutrition(Recipe(**dish["recipe"])).model_dump()

    @start()
    def inspect_pantry(self):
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
        with crew.metered(state):  # model steps and tokens count against this order (state.model_steps, state.tokens)
            report = crew.inspect_pantry(to_check)
        approved = {rules.as_listed(item) for item in report.usable}
        state.usable = [item for item in to_check if item in approved]
        state.rejected += [item for item in to_check if item not in approved]
        if not state.usable:
            state.reason = "The pantry inspector found nothing to cook with."
        self.note(f"Inspector: {len(state.usable)} usable, {len(state.rejected)} set aside.")
        if state.rejected:  # how many, never the player's own text
            self.log("WARNING", "items_set_aside", count=len(state.rejected))

    @listen(or_(inspect_pantry, "redo"))
    def cook(self):
        state = self.state
        if state.reason:
            return None
        state.attempt += 1
        self.note(f"Chef: cooking attempt {state.attempt} of {rules.MAX_ATTEMPTS}.")
        with crew.metered(state):
            return crew.cook(state.usable, state.allergies, state.servings, state.feedback)

    @router(cook)
    def check_and_judge(self, dish):
        state = self.state
        if dish is None:
            return "refuse"
        recipe = dish["recipe"]
        clashes = rules.unsafe(recipe_text(recipe), state.allergies)
        if clashes:
            state.reason = f"Refused for safety: the recipe contains {', '.join(clashes)}."
            self.log("WARNING", "allergy_check_failed", allergens=clashes, attempt=state.attempt)
            self.note("Allergy check: failed. The dish will not be served.")
            return "refuse"
        self.note("Allergy check: passed.")
        with crew.metered(state):
            verdict = crew.judge(recipe)
        state.rounds.append({"attempt": state.attempt, "recipe": recipe.model_dump(),
                             "nutrition": None, "score": verdict.score,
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
        self.add_nutrition(self.state.served)
        self.note("Served!")
        self.log("INFO", "dish_served", score=self.state.served["score"], attempts=self.state.attempt)

    @listen("refuse")
    def refuse_dish(self):
        self.state.outcome = "refused"
        self.state.best = max(self.state.rounds, key=lambda r: r["score"]) if self.state.rounds else None
        if self.state.best:
            self.add_nutrition(self.state.best)
        self.note("Not served.")
        self.log("INFO", "dish_refused", attempts=self.state.attempt, reason=self.state.reason)


def run_order(ingredients, allergies, servings=2, cooking=None, request_id=None, player=None):
    cooking = cooking or CookingFlow()
    cooking.kickoff(inputs={"ingredients": list(ingredients) if not isinstance(ingredients, str) else [ingredients],
                            "allergies": list(allergies), "servings": servings,
                            "request_id": request_id, "player": player})
    return cooking.state
