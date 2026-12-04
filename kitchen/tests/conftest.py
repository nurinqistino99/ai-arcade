import os

os.environ["LLM_PROVIDER"] = "fake"
os.environ.pop("LLM_API_KEY", None)
os.environ["INTERNAL_SECRET"] = "test-internal-secret-" + "k" * 20
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"

import pytest

import crew
import jobs
from models import Nutrition, PantryReport, Recipe, Verdict

SAFE_RECIPE = Recipe(title="Golden Rice Bowl", ingredients=["2 cups rice", "1 carrot"],
                     steps=["Cook the rice.", "Add the carrot."])


class Kitchen:
    def __init__(self, scores=(8,), recipe=SAFE_RECIPE):
        self.scores = list(scores)
        self.recipe = recipe
        self.cooked, self.judged, self.inspected = [], [], []

    def inspect(self, ingredients):
        self.inspected.append(list(ingredients))
        return PantryReport(usable=list(ingredients))

    def cook(self, ingredients, allergies, servings, feedback):
        self.cooked.append({"ingredients": list(ingredients), "allergies": list(allergies), "feedback": feedback})
        return {"recipe": self.recipe, "nutrition": Nutrition(calories_per_serving=400, tip="Drink water.")}

    def judge(self, recipe):
        self.judged.append(recipe)
        score = self.scores[min(len(self.judged), len(self.scores)) - 1]
        return Verdict(score=score, comment=f"Scored {score}.", improvement=f"Try harder than {score}.")


@pytest.fixture
def kitchen(monkeypatch):
    fake = Kitchen()
    monkeypatch.setattr(crew, "inspect_pantry", fake.inspect)
    monkeypatch.setattr(crew, "cook", lambda *a: fake.cook(*a))
    monkeypatch.setattr(crew, "judge", fake.judge)
    return fake


@pytest.fixture(autouse=True)
def no_jobs_left(monkeypatch):
    # Asking for monkeypatch first means the fakes are undone only after this
    # fixture ends, so a cooking thread from this test never meets the next test's fakes.
    jobs.forget_all()
    yield
    for job in list(jobs.JOBS.values()):
        job.done.wait(10)
    jobs.forget_all()
