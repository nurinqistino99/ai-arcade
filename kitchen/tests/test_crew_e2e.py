"""Real CrewAI agents, tasks and flow, but with the practice model, so no network."""
import pytest

import arcade
import crew
from flow import run_order


@pytest.fixture
def seen(monkeypatch):
    prompts = {}

    def practice(model_role):
        return arcade.practice_crewai_llm(crew.GAME, model_role, seen=prompts.setdefault(model_role, []))

    monkeypatch.setattr(crew, "make_llm", practice)
    return prompts


def test_a_full_order_through_real_crewai_is_served(seen):
    state = run_order(["rice", "carrot", "onion", "soy sauce"], [])
    assert state.outcome == "served"
    assert state.served["recipe"]["title"] == "Golden Rice and Vegetable Stir-Fry"
    assert state.served["nutrition"]["calories_per_serving"] == 420
    assert set(seen) == {"kitchen_inspector", "kitchen_chef", "kitchen_nutritionist", "kitchen_critic"}


def test_the_critic_sees_the_recipe_as_marked_material_only(seen):
    run_order(["rice", "carrot", "onion", "kale"], [])
    critic = "\n".join(seen["kitchen_critic"])
    assert "<recipe_to_judge>" in critic
    assert "kale" not in critic, "the critic gets only the recipe, not the player's list"


def test_the_inspector_gets_the_items_as_data(seen):
    run_order(["rice", "carrot"], [])
    assert "<items>\n- rice\n- carrot\n</items>" in "\n".join(seen["kitchen_inspector"])


def test_a_bad_shape_is_retried_once_then_fails(monkeypatch):
    calls = []

    def broken(model_role):
        return arcade.practice_crewai_llm(crew.GAME, model_role, answer=lambda p: "I refuse to use JSON.",
                                          seen=calls)

    monkeypatch.setattr(crew, "make_llm", broken)
    with pytest.raises(crew.BadAnswer):
        crew.judge(crew.Recipe(title="Rice", ingredients=["rice"], steps=["Cook it."]))
    assert len(calls) >= 2, "one retry before giving up"


def test_a_good_answer_on_the_retry_is_used(monkeypatch):
    answers = iter(["not json", '{"score": 9, "comment": "Lovely.", "improvement": "More salt."}'])
    monkeypatch.setattr(crew, "make_llm", lambda role: arcade.practice_crewai_llm(
        crew.GAME, role, answer=lambda p: next(answers, '{"score": 9, "comment": "x", "improvement": "y"}')))
    verdict = crew.judge(crew.Recipe(title="Rice", ingredients=["rice"], steps=["Cook it."]))
    assert verdict.score == 9


def test_the_practice_model_counts_its_own_tokens_without_a_warning_on_every_call(caplog):
    llm = arcade.practice_crewai_llm(crew.GAME, "kitchen_chef")
    with caplog.at_level("WARNING"):
        count = llm.get_input_tokens_count("x" * 40)
    assert count >= 10
    assert "approximate" not in caplog.text
