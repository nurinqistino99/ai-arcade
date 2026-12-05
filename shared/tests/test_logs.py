"""Stage 11: structured logs (handout Stage 11, brief 9.3)."""
import json
import logging

import pytest

import logs
import recorder


def lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")]


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(logs, "SERVICE_NAME", "kitchen")
    monkeypatch.delenv("LOG_DIR", raising=False)
    logs.reset_handlers()
    yield
    logs.reset_handlers()


# --- the handout's names ---

def test_the_handout_names():
    assert {"password", "token", "api_key", "secret", "authorization", "cookie"} <= logs.NEVER_LOG
    assert logs.MAX_FIELD_LENGTH == 300
    assert logs.new_request_id().startswith("req_") and len(logs.new_request_id()) == 16
    assert logs.new_request_id() != logs.new_request_id()


# --- one JSON object per line ---

def test_one_json_line_with_time_service_level_event_and_request_id(capsys):
    logs.log_event("info", "dish_served", "req_0123456789ab", player="AR-AB12CD34", game="kitchen", score=8)
    [line] = lines(capsys)
    assert line["service"] == "kitchen" and line["level"] == "INFO" and line["event"] == "dish_served"
    assert line["request_id"] == "req_0123456789ab" and line["player"] == "AR-AB12CD34" and line["score"] == 8
    assert line["time"].endswith("Z") and "T" in line["time"]


def test_the_service_name_can_come_from_the_settings(monkeypatch):
    monkeypatch.setenv("SERVICE_NAME", "quiz")
    assert logs.service_name("gateway") == "quiz"
    monkeypatch.delenv("SERVICE_NAME")
    assert logs.service_name("gateway") == "gateway"


# --- what is never written down ---

@pytest.mark.parametrize("name", ["password", "password_again", "access_token", "refresh-token", "LLM_API_KEY",
                                  "x-internal-secret", "Authorization", "set-cookie", "email", "prompt"])
def test_a_field_named_like_a_secret_is_hidden(name):
    assert logs.clean_fields({name: "hunter2-secret-value"})[name] == "[hidden]"


def test_token_counts_are_not_mistaken_for_tokens():
    cleaned = logs.clean_fields({"input_tokens": 412, "output_tokens": 96})
    assert cleaned == {"input_tokens": 412, "output_tokens": 96}


def test_a_secret_inside_a_value_is_hidden_too():
    cleaned = logs.clean_fields({"message": "key sk-abcdefghijklmnop1234 and jwt eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl "
                                            "from player@example.com"})
    text = cleaned["message"]
    assert "sk-abcdefghijklmnop1234" not in text and "eyJhbGciOi" not in text and "player@example.com" not in text


def test_nested_fields_are_cleaned():
    cleaned = logs.clean_fields({"order": {"servings": 2, "token": "abc"}, "items": [{"password": "x"}]})
    assert cleaned == {"order": {"servings": 2, "token": "[hidden]"}, "items": [{"password": "[hidden]"}]}


def test_a_long_value_such_as_a_whole_prompt_is_cut():
    cleaned = logs.clean_fields({"reason": "x" * 5000})
    assert len(cleaned["reason"]) <= logs.MAX_FIELD_LENGTH + len(logs.CUT)


def test_a_logged_password_never_reaches_the_output(capsys):
    logs.log_event("WARNING", "sign_in_failed", "req_0123456789ab", password="Tr0ub4dor&3", email="a@b.co")
    out = capsys.readouterr().out
    assert "Tr0ub4dor&3" not in out and "a@b.co" not in out and "sign_in_failed" in out


# --- the request ID of the current click ---

def test_the_request_id_and_player_of_the_current_click_are_used_when_none_is_given(capsys):
    with logs.request_context("req_aaaaaaaaaaaa", "AR-PLAYER01"):
        logs.log_event("INFO", "step", None)
    logs.log_event("INFO", "outside", None)
    inside, outside = lines(capsys)
    assert inside["request_id"] == "req_aaaaaaaaaaaa" and inside["player"] == "AR-PLAYER01"
    assert outside["request_id"] is None


def test_only_a_well_formed_request_id_is_reused():
    assert logs.valid_request_id("req_0123456789ab")
    assert not logs.valid_request_id("req_0123456789ab\nFAKE LOG LINE")
    assert not logs.valid_request_id("")


# --- model calls: the logs and the cost report agree ---

def test_a_recorded_model_call_is_also_one_log_line(capsys, monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    monkeypatch.setenv("PRICE_INPUT_PER_M", "0.10")
    monkeypatch.setenv("PRICE_OUTPUT_PER_M", "0.50")
    with logs.request_context("req_bbbbbbbbbbbb", "AR-PLAYER01"):
        recorder.record("quiz", "writer", 0.0, 1000, 200, "some-model")
    [line] = lines(capsys)
    assert line["event"] == "model_call" and line["request_id"] == "req_bbbbbbbbbbbb"
    assert line["model"] == "some-model" and line["input_tokens"] == 1000 and line["output_tokens"] == 200
    assert line["cost_usd"] == pytest.approx(recorder.cost(recorder.CALLS[0]))
    assert line["outcome"] == "ok" and "latency_ms" in line


def test_timed_model_call_times_the_call_records_it_and_returns_the_answer(capsys, monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    answer = logs.timed_model_call("mystery", "interrogate", "req_cccccccccccc",
                                   lambda: {"value": "I was in the library.", "input_tokens": 300, "output_tokens": 40},
                                   model="m")
    assert answer == "I was in the library."
    assert recorder.CALLS[0]["step"] == "interrogate" and recorder.CALLS[0]["input_tokens"] == 300
    assert lines(capsys)[0]["request_id"] == "req_cccccccccccc"


def test_a_failed_model_call_is_recorded_and_logged_as_an_error(capsys, monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])

    def broken():
        raise TimeoutError("slow")
    with pytest.raises(TimeoutError):
        logs.timed_model_call("mystery", "interrogate", "req_cccccccccccc", broken, model="m")
    assert recorder.CALLS[0]["outcome"] == "error"
    assert lines(capsys)[0]["level"] == "ERROR"


def test_the_recorder_keeps_a_limited_number_of_calls_in_a_long_running_service(monkeypatch):
    monkeypatch.setattr(recorder, "CALLS", [])
    monkeypatch.setattr(recorder, "MAX_KEPT", 5)
    for _ in range(8):
        recorder.record("quiz", "host", 0.0, 1, 1, "m")
    assert len(recorder.CALLS) == 5


def test_the_level_can_be_raised_in_the_settings_to_keep_a_script_quiet(capsys, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    logs.reset_handlers()
    logs.log_event("INFO", "model_call", None)
    logs.log_event("ERROR", "order_failed", None)
    assert [line["event"] for line in lines(capsys)] == ["order_failed"]


# --- housekeeping: files rotate and old ones are deleted ---

def test_with_a_log_folder_lines_also_go_to_a_file_that_rotates_every_night(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_DIR", str(tmp_path))
    monkeypatch.setenv("LOG_KEEP_DAYS", "7")
    logs.reset_handlers()
    logs.log_event("INFO", "dish_served", "req_0123456789ab")
    handler = next(h for h in logs.LOGGER.handlers if isinstance(h, logging.handlers.TimedRotatingFileHandler))
    assert handler.when == "MIDNIGHT" and handler.backupCount == 7
    handler.flush()
    assert "dish_served" in (tmp_path / "kitchen.log").read_text(encoding="utf-8")


def test_a_relative_log_folder_is_inside_the_repository_so_all_services_share_it(tmp_path, monkeypatch):
    monkeypatch.setattr(logs, "ROOT", tmp_path)
    monkeypatch.setenv("LOG_DIR", "logs")
    logs.reset_handlers()
    logs.log_event("INFO", "dish_served", None)
    for handler in logs.LOGGER.handlers:
        handler.flush()
    assert (tmp_path / "logs" / "kitchen.log").exists()
