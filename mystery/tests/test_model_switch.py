from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_openai import ChatOpenAI

import arcade

SERVICE = Path(__file__).resolve().parents[1]


@pytest.fixture
def real_settings(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "any-model-name-from-env")
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    monkeypatch.delenv("MODEL_MYSTERY_SUSPECT", raising=False)


def test_fake_provider_gives_the_practice_model():
    assert isinstance(arcade.langchain_model("mystery"), GenericFakeChatModel)


def test_switching_provider_and_model_in_env_needs_no_code_change(real_settings):
    model = arcade.langchain_model("mystery", "mystery_suspect")
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "any-model-name-from-env"


def test_a_role_can_use_its_own_model(real_settings, monkeypatch):
    monkeypatch.setenv("MODEL_MYSTERY_SUSPECT", "a-different-model")
    assert arcade.langchain_model("mystery", "mystery_suspect").model_name == "a-different-model"
    assert arcade.langchain_model("mystery", "mystery_narrator").model_name == "any-model-name-from-env"


def test_an_empty_override_falls_back_to_the_default_model(real_settings, monkeypatch):
    monkeypatch.setenv("MODEL_MYSTERY_SUSPECT", "")
    assert arcade.model_name("mystery_suspect") == "any-model-name-from-env"


def test_no_model_or_provider_name_is_written_in_the_code():
    names = ["gpt-", "claude-", "gemini-", "openai", "anthropic"]
    for path in SERVICE.glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        assert not any(name in text for name in names), path.name
