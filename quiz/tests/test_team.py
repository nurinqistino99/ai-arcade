"""Real ADK agents and workflow, with the practice model, so no network."""
import json

import pytest

import arcade
import recorder
import team
from models import Question
from quiz_agents import agent as agents

PUBLIC = {"question": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Mercury"]}


@pytest.fixture
def seen(monkeypatch):
    prompts = {}
    monkeypatch.setattr(agents, "get_model", lambda name: arcade.practice_adk_model(
        "quiz", f"quiz_{name}", seen=prompts.setdefault(name, [])))
    return prompts


def test_the_writer_returns_a_question_with_a_key(seen):
    question = team.write_question("Space", [])
    assert isinstance(question, Question) and 0 <= question.correct <= 3


def test_the_writer_is_told_the_topic_and_what_was_already_asked(seen):
    team.write_question("Space", ["Which planet is known as the Red Planet?"])
    prompt = seen["writer"][0]
    assert "Space" in prompt and "- Which planet is known as the Red Planet?" in prompt


def test_the_panel_of_five_answers_together(seen):
    answers = team.ask_panel(PUBLIC)
    assert set(answers) == {"fact_checker", "host", "rookie", "professor", "joker"}
    assert set(seen) == set(answers), "each agent was called once"
    assert all(0 <= answers[n].choice <= 3 for n in ("fact_checker", "rookie", "professor", "joker"))


def test_no_panel_member_ever_sees_the_answer_key(seen):
    question = team.write_question("Space", [])
    team.ask_panel({"question": question.question, "options": question.options})
    for name in ("fact_checker", "host", "rookie", "professor", "joker"):
        text = "\n".join(seen[name])
        assert '"correct"' not in text, name
        assert question.question in text, "they do see the question"


def test_each_persona_is_in_its_own_contestant_only(seen):
    team.ask_panel(PUBLIC)
    assert "Zippy Lee" in seen["rookie"][0] and "Zippy Lee" not in seen["professor"][0]
    assert "Captain Pun" in seen["joker"][0]


def test_each_agent_has_its_own_temperature():
    members = {member.name: member for member in agents.panel_members()}
    temperatures = {name: m.generate_content_config.temperature for name, m in members.items()}
    assert temperatures == {"fact_checker": 0.0, "host": 0.9, "rookie": 0.7, "professor": 0.1, "joker": 0.7}


def test_every_call_is_recorded_with_its_model_on_the_server(seen, monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    # A real provider in the settings (the `seen` fixture still answers with the practice model, no network),
    # so the recorder writes the configured model names. With LLM_PROVIDER=fake it writes "fake".
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "default-model")
    monkeypatch.setenv("MODEL_QUIZ_PROFESSOR", "professor-model")
    team.ask_panel(PUBLIC)
    models = {call["step"]: call["model"] for call in recorder.CALLS}
    assert models["professor"] == "professor-model"
    assert models["rookie"] == "default-model", "the rookie falls back to LLM_MODEL"


def test_a_bad_shape_is_tried_again_then_fails(monkeypatch):
    calls = []
    monkeypatch.setattr(agents, "get_model", lambda name: arcade.practice_adk_model(
        "quiz", f"quiz_{name}", answer=lambda p: "I will not use JSON.", seen=calls))
    with pytest.raises(team.BadAnswer):
        team.write_question("Space", [])
    assert len(calls) == team.TRIES


def test_a_good_answer_on_the_second_try_is_used(monkeypatch):
    answers = iter(["nope", json.dumps({"question": "Q?", "options": ["a", "b", "c", "d"], "correct": 2})])
    monkeypatch.setattr(agents, "get_model", lambda name: arcade.practice_adk_model(
        "quiz", f"quiz_{name}", answer=lambda p: next(answers)))
    assert team.write_question("Space", []).correct == 2


def test_with_the_practice_model_the_fact_checker_agrees_after_shuffling(seen):
    import rules
    for _ in range(4):
        question = rules.shuffled(team.write_question("Space", []))
        answers = team.ask_panel({"question": question.question, "options": question.options})
        assert answers["fact_checker"].choice == question.correct
        assert answers["professor"].choice == question.correct
