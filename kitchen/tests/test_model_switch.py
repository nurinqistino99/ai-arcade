from pathlib import Path

import pytest

import arcade
import crew

SERVICE = Path(__file__).resolve().parents[1]


@pytest.fixture
def real_settings(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "any-model-name-from-env")
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    for role in ("INSPECTOR", "CHEF", "NUTRITIONIST", "CRITIC"):
        monkeypatch.delenv(f"MODEL_KITCHEN_{role}", raising=False)


def is_practice(llm):
    return type(llm).__name__ == "PracticeLLM"


def test_fake_provider_gives_the_practice_model():
    assert is_practice(crew.make_llm("kitchen_chef"))


def test_switching_provider_and_model_in_env_needs_no_code_change(real_settings):
    llm = crew.make_llm("kitchen_chef")
    assert not is_practice(llm), "a real model is built from .env"
    assert llm.model == "any-model-name-from-env"


def test_the_critic_can_use_its_own_model(real_settings, monkeypatch):
    monkeypatch.setenv("MODEL_KITCHEN_CRITIC", "a-different-model")
    assert crew.make_llm("kitchen_critic").model == "a-different-model"
    assert crew.make_llm("kitchen_chef").model == "any-model-name-from-env"


def test_an_empty_critic_override_falls_back_to_the_default_model(real_settings, monkeypatch):
    monkeypatch.setenv("MODEL_KITCHEN_CRITIC", "")
    assert crew.make_llm("kitchen_critic").model == "any-model-name-from-env"


def test_no_model_or_provider_name_is_written_in_the_code():
    names = ["gpt-", "claude-", "gemini-", "openai", "anthropic"]
    for path in SERVICE.glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        assert not any(name in text for name in names), path.name
