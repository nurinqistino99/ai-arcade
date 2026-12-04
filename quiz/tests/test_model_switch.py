from pathlib import Path

import pytest
from google.adk.models.lite_llm import LiteLlm

import arcade
import llm

SERVICE = Path(__file__).resolve().parents[1]
ROLES = ["WRITER", "FACT_CHECKER", "HOST", "ROOKIE", "PROFESSOR", "JOKER"]


@pytest.fixture
def real_settings(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "any-model-name-from-env")
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    for role in ROLES:
        for prefix in ("MODEL", "PROVIDER", "API_KEY", "BASE_URL"):
            monkeypatch.delenv(f"{prefix}_QUIZ_{role}", raising=False)


def test_fake_provider_gives_the_practice_model():
    assert type(llm.get_model("professor")).__name__ == "PracticeLlm"


def test_switching_provider_and_model_in_env_needs_no_code_change(real_settings):
    model = llm.get_model("professor")
    assert isinstance(model, LiteLlm)
    assert model.model == "openai/any-model-name-from-env"


def test_each_contestant_can_use_its_own_model_and_provider(real_settings, monkeypatch):
    monkeypatch.setenv("MODEL_QUIZ_ROOKIE", "small-cheap-model")
    monkeypatch.setenv("MODEL_QUIZ_PROFESSOR", "strong-model")
    monkeypatch.setenv("PROVIDER_QUIZ_JOKER", "second-provider")
    monkeypatch.setenv("MODEL_QUIZ_JOKER", "joker-model")
    assert llm.get_model("rookie").model == "openai/small-cheap-model"
    assert llm.get_model("professor").model == "openai/strong-model"
    assert llm.get_model("joker").model == "second-provider/joker-model"
    assert llm.get_model("host").model == "openai/any-model-name-from-env", "an empty override falls back"


def test_one_contestant_can_stay_on_the_practice_model(real_settings, monkeypatch):
    monkeypatch.setenv("PROVIDER_QUIZ_JOKER", "fake")
    assert type(llm.get_model("joker")).__name__ == "PracticeLlm"
    assert isinstance(llm.get_model("rookie"), LiteLlm)


def test_no_model_or_provider_name_is_written_in_the_code():
    names = ["gpt-", "claude-", "gemini-", "openai", "anthropic"]
    for path in [*SERVICE.glob("*.py"), *SERVICE.glob("quiz_agents/*.py")]:
        text = path.read_text(encoding="utf-8").lower()
        assert not any(name in text for name in names), path.name


def test_a_setting_a_model_cannot_take_is_left_out_not_an_error(real_settings):
    # Found in Phase 9: a reasoning model refused temperature=0.7 and the quiz writer failed.
    assert llm.get_model("writer")._additional_args["drop_params"] is True


def test_reasoning_effort_is_sent_only_when_env_sets_it(real_settings, monkeypatch):
    monkeypatch.delenv("LLM_REASONING_EFFORT", raising=False)
    assert "reasoning_effort" not in llm.get_model("host")._additional_args
    monkeypatch.setenv("LLM_REASONING_EFFORT", "none")
    assert llm.get_model("host")._additional_args["reasoning_effort"] == "none"
