import json
import socket
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import arcade
import fake_model
import recorder

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "shared"


@pytest.fixture(autouse=True)
def practice_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("LLM_MODEL", "fake")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)


@pytest.fixture
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("The practice model must never use the network")
    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


def test_setting_returns_the_value_without_spaces(monkeypatch):
    monkeypatch.setenv("ARCADE_TEST_VALUE", "  hello  ")
    assert arcade.setting("ARCADE_TEST_VALUE") == "hello"


def test_missing_required_setting_names_the_setting(monkeypatch):
    monkeypatch.delenv("ARCADE_TEST_MISSING", raising=False)
    with pytest.raises(RuntimeError, match="ARCADE_TEST_MISSING is not set"):
        arcade.setting("ARCADE_TEST_MISSING")


def test_empty_setting_counts_as_missing(monkeypatch):
    monkeypatch.setenv("ARCADE_TEST_MISSING", "   ")
    with pytest.raises(RuntimeError, match="ARCADE_TEST_MISSING"):
        arcade.setting("ARCADE_TEST_MISSING")


def test_missing_optional_setting_uses_the_default(monkeypatch):
    monkeypatch.delenv("ARCADE_TEST_MISSING", raising=False)
    assert arcade.setting("ARCADE_TEST_MISSING", "fallback") == "fallback"


def test_program_stops_at_start_up_and_names_the_missing_setting():
    code = "import arcade; arcade.setting('ARCADE_TEST_MISSING')"
    env = {"PATH": "", "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")}
    result = subprocess.run([sys.executable, "-c", code], cwd=SHARED, env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "ARCADE_TEST_MISSING is not set. Add it to .env" in result.stderr


def test_model_switch_has_the_same_four_settings():
    assert set(arcade.llm_settings()) == {"LLM_PROVIDER", "LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"}


def test_fake_is_the_safe_default(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER")
    assert arcade.llm_settings()["LLM_PROVIDER"] == "fake"
    assert arcade.is_fake()


def test_a_real_provider_is_not_fake(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    assert not arcade.is_fake()


def test_fake_provider_ignores_capitals(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "FAKE")
    assert arcade.is_fake()


@pytest.mark.parametrize("game", ["mystery", "kitchen", "quiz"])
def test_practice_model_answers_every_game_with_no_network(no_network, game):
    reply = fake_model.fake_reply(game)
    assert isinstance(reply, str) and reply.strip()


def test_practice_kitchen_answer_is_a_recipe():
    recipe = json.loads(fake_model.fake_reply("kitchen"))
    assert recipe["title"] and recipe["ingredients"] and recipe["steps"]


def test_practice_quiz_answer_is_an_answer():
    answer = json.loads(fake_model.fake_reply("quiz"))
    assert answer["choice"] in (0, 1, 2, 3)
    assert answer["reason"]


def test_practice_model_gives_the_same_answer_every_time():
    assert fake_model.fake_reply("mystery") == fake_model.fake_reply("mystery")


def test_one_line_check_script_gets_an_answer():
    code = "from fake_model import fake_reply; print(fake_reply('mystery'))"
    result = subprocess.run([sys.executable, "-c", code], cwd=SHARED, capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.strip()


def test_recorder_notes_every_field(monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    started = time.time() - 1.5
    recorder.record("quiz", "contestant", started, 120, 30, "fake", outcome="ok", retries=1)
    call = recorder.CALLS[0]
    assert call["game"] == "quiz" and call["step"] == "contestant"
    assert call["started"] == started and call["seconds"] >= 1.5
    assert call["input_tokens"] == 120 and call["output_tokens"] == 30
    assert call["model"] == "fake" and call["outcome"] == "ok" and call["retries"] == 1
    assert call["ended"] >= call["started"] + 1.5
    assert call["run"] is None, "outside report.py a call belongs to no numbered run"


def test_recorder_stamps_the_run_number_report_py_is_playing(monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    monkeypatch.setattr(recorder, "RUN", 7)
    recorder.record("kitchen", "cook", time.time(), 1, 1, "fake")
    assert recorder.CALLS[0]["run"] == 7


def test_recorder_keeps_calls_in_order(monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    recorder.record("mystery", "interrogate", time.time(), 1, 1, "fake")
    recorder.record("mystery", "judge", time.time(), 1, 1, "fake", outcome="error")
    assert [c["step"] for c in recorder.CALLS] == ["interrogate", "judge"]
    assert recorder.CALLS[1]["outcome"] == "error"


def test_env_example_lists_names_with_no_values():
    lines = [l.strip() for l in (ROOT / ".env.example").read_text().splitlines()]
    settings = [l for l in lines if l and not l.startswith("#")]
    names = {l.split("=")[0] for l in settings}
    assert {"LLM_PROVIDER", "LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"} <= names
    assert all(l.endswith("=") for l in settings), "every setting must have no value"


def test_git_ignores_env():
    result = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=ROOT)
    assert result.returncode == 0
    tracked = subprocess.run(["git", "ls-files", ".env"], cwd=ROOT, capture_output=True, text=True)
    assert tracked.stdout.strip() == ""


@pytest.fixture
def two_providers(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "default-model")
    monkeypatch.setenv("LLM_API_KEY", "default-key")
    for name in ("MODEL", "PROVIDER", "API_KEY", "BASE_URL"):
        monkeypatch.delenv(f"{name}_QUIZ_JOKER", raising=False)


def test_a_role_with_no_overrides_uses_the_defaults(two_providers):
    s = arcade.role_settings("quiz_joker")
    assert (s["LLM_PROVIDER"], s["LLM_MODEL"], s["LLM_API_KEY"]) == ("openai", "default-model", "default-key")


def test_a_role_can_use_another_provider_and_key(two_providers, monkeypatch):
    monkeypatch.setenv("PROVIDER_QUIZ_JOKER", "second-provider")
    monkeypatch.setenv("MODEL_QUIZ_JOKER", "joker-model")
    monkeypatch.setenv("API_KEY_QUIZ_JOKER", "second-key")
    s = arcade.role_settings("quiz_joker")
    assert (s["LLM_PROVIDER"], s["LLM_MODEL"], s["LLM_API_KEY"]) == ("second-provider", "joker-model", "second-key")
    assert arcade.role_settings("quiz_rookie")["LLM_PROVIDER"] == "openai", "other roles keep the default"


def test_one_role_can_stay_fake_while_the_default_is_real(two_providers, monkeypatch):
    monkeypatch.setenv("PROVIDER_QUIZ_JOKER", "fake")
    assert arcade.is_fake("quiz_joker") and not arcade.is_fake("quiz_rookie")


def test_practice_question_writer_does_not_repeat_listed_questions():
    first = json.loads(fake_model.fake_reply("quiz", "quiz_writer"))
    second = json.loads(fake_model.fake_reply("quiz", "quiz_writer", f"Already asked:\n- {first['question']}"))
    assert first["question"] != second["question"]
    assert len(first["options"]) == 4 and first["correct"] == 0


def test_practice_panel_knows_its_own_questions_after_shuffling():
    prompt = "Question: How many legs does a spider have?\nOptions:\n0) Six\n1) Ten\n2) Eight\n3) Four"
    assert json.loads(fake_model.fake_reply("quiz", "quiz_fact_checker", prompt))["choice"] == 2
    assert json.loads(fake_model.fake_reply("quiz", "quiz_professor", prompt))["choice"] == 2
    assert json.loads(fake_model.fake_reply("quiz", "quiz_rookie", prompt))["choice"] == 0
    assert json.loads(fake_model.fake_reply("quiz", "quiz_joker", prompt))["choice"] == 3


def test_settings_file_saved_with_a_hidden_bom_mark_still_works(tmp_path, monkeypatch):
    # Some Windows editors put an invisible BOM at the start of the file. The first line must still be read.
    monkeypatch.delenv("ARCADE_BOM_TEST", raising=False)
    env_file = tmp_path / "settings.env"
    env_file.write_bytes(b"\xef\xbb\xbfARCADE_BOM_TEST=openai\nOTHER=1\n")
    arcade.load_settings(env_file)
    assert arcade.setting("ARCADE_BOM_TEST") == "openai"


def test_calls_made_with_the_practice_model_are_recorded_as_fake(monkeypatch):
    # The cost report prices calls by model, so a free practice call must never carry a real model's name.
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("LLM_MODEL", "some-real-model")
    assert arcade.model_label("quiz_host") == "fake"
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("MODEL_QUIZ_HOST", "a-cheaper-model")
    assert arcade.model_label("quiz_host") == "a-cheaper-model"
    assert arcade.model_label("quiz_writer") == "some-real-model"


# --- Phase 16: in Docker a secret is read from a file (NAME_FILE), so it is never written in docker-compose.yml ---

def test_setting_can_come_from_a_file_named_in_NAME_FILE(monkeypatch, tmp_path):
    secret_file = tmp_path / "jwt_secret"
    secret_file.write_text("from-the-file\n", encoding="utf-8")
    monkeypatch.delenv("ARCADE_TEST_SECRET", raising=False)
    monkeypatch.setenv("ARCADE_TEST_SECRET_FILE", str(secret_file))
    assert arcade.setting("ARCADE_TEST_SECRET") == "from-the-file"


def test_the_setting_itself_wins_over_its_file(monkeypatch, tmp_path):
    secret_file = tmp_path / "jwt_secret"
    secret_file.write_text("from-the-file", encoding="utf-8")
    monkeypatch.setenv("ARCADE_TEST_SECRET", "from-env")
    monkeypatch.setenv("ARCADE_TEST_SECRET_FILE", str(secret_file))
    assert arcade.setting("ARCADE_TEST_SECRET") == "from-env"


def test_a_missing_or_empty_file_counts_as_not_set(monkeypatch, tmp_path):
    monkeypatch.delenv("ARCADE_TEST_SECRET", raising=False)
    monkeypatch.setenv("ARCADE_TEST_SECRET_FILE", str(tmp_path / "not_there"))
    assert arcade.setting("ARCADE_TEST_SECRET", "fallback") == "fallback"
    (tmp_path / "empty").write_text("  \n", encoding="utf-8")
    monkeypatch.setenv("ARCADE_TEST_SECRET_FILE", str(tmp_path / "empty"))
    with pytest.raises(RuntimeError, match="ARCADE_TEST_SECRET is not set"):
        arcade.setting("ARCADE_TEST_SECRET")


def test_the_player_build_ignores_any_env_file(tmp_path):
    """The player build's launcher passes every setting itself; a .env lying around must not change them."""
    (tmp_path / ".env").write_text("ARCADE_TEST_FROM_FILE=leaked\n", encoding="utf-8")
    code = "import os, arcade; print(os.environ.get('ARCADE_TEST_FROM_FILE', 'none'))"
    env = {**os.environ, "PYTHONPATH": str(SHARED)}
    env.pop("ARCADE_TEST_FROM_FILE", None)
    env.pop("ARCADE_NO_DOTENV", None)
    normal = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True)
    player = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env={**env, "ARCADE_NO_DOTENV": "1"},
                            capture_output=True, text=True)
    assert normal.stdout.strip() == "leaked", normal.stderr
    assert player.stdout.strip() == "none", player.stderr
