import os

os.environ["LLM_PROVIDER"] = "fake"
os.environ["PHOENIX_COLLECTOR_ENDPOINT"] = ""  # tests never send traces, whatever .env says
os.environ.pop("LLM_API_KEY", None)
os.environ["INTERNAL_SECRET"] = "test-internal-secret-" + "q" * 20

import pytest

import engine
import team
from models import Answer, HostLine, Question

PLAYER = "AR-ONE"
QUESTIONS = [Question(question=f"Question number {n}?", options=[f"Right {n}", "Wrong A", "Wrong B", "Wrong C"],
                      correct=0) for n in range(1, 9)]


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Panel:
    """A pretend team. The professor finds the right text, the rookie always picks option 0, the joker
    always picks option 3, and the fact checker agrees with the professor unless told otherwise."""

    def __init__(self):
        self.written, self.shown = [], []
        self.fact_checker_wrong = False
        self.writer_fails = 0
        self.good = 0

    def write_question(self, topic, asked):
        self.written.append({"topic": topic, "asked": list(asked)})
        if self.writer_fails:
            self.writer_fails -= 1
            raise team.BadAnswer("not a question")
        self.good += 1
        return QUESTIONS[self.good - 1]

    def ask_panel(self, question):
        self.shown.append(question)
        right = next(i for i, text in enumerate(question["options"]) if text.startswith("Right"))
        checker = (right + 1) % 4 if self.fact_checker_wrong else right
        return {"fact_checker": Answer(choice=checker, reason="Checked."),
                "host": HostLine(line="Here we go!"),
                "rookie": Answer(choice=0, reason="Ooh! The first one!"),
                "professor": Answer(choice=right, reason="Option, because it is right."),
                "joker": Answer(choice=3, reason="Arr, the last one be the funniest!")}


@pytest.fixture
def clock(monkeypatch):
    fake = Clock()
    monkeypatch.setattr(engine, "clock", fake)
    return fake


@pytest.fixture
def panel(monkeypatch):
    fake = Panel()
    monkeypatch.setattr(team, "write_question", fake.write_question)
    monkeypatch.setattr(team, "ask_panel", fake.ask_panel)
    return fake


@pytest.fixture(autouse=True)
def no_games_left():
    engine.forget_all()
    yield
    engine.forget_all()
