"""Stage 11: Midnight Mansion's logs follow the gateway's request ID; no secret is written."""
import json
import os

from fastapi.testclient import TestClient

import case
import main
from conftest import OWNER

GATEWAY = {"x-internal-secret": os.environ["INTERNAL_SECRET"], "x-player-id": OWNER,
           "x-request-id": "req_aaaaaaaaaaaa"}


def lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")]


def test_the_request_and_its_model_call_carry_the_gateways_request_id(spy, capsys):
    with TestClient(main.app) as client:
        game = client.post("/games", headers=GATEWAY).json()["id"]
        capsys.readouterr()
        response = client.post(f"/games/{game}/ask", json={"suspect": "s1", "question": "Where were you?"},
                               headers=GATEWAY)
    assert response.headers["x-request-id"] == "req_aaaaaaaaaaaa"
    found = lines(capsys)
    call = next(l for l in found if l["event"] == "model_call")
    request = next(l for l in found if l["event"] == "request")
    assert call["service"] == request["service"] == "mystery"
    assert call["request_id"] == request["request_id"] == "req_aaaaaaaaaaaa"
    assert call["player"] == request["player"] == OWNER
    assert call["step"] == "interrogate" and "input_tokens" in call and "latency_ms" in call


def test_a_forged_request_id_is_replaced(spy):
    with TestClient(main.app) as client:
        response = client.post("/games", headers={**GATEWAY, "x-request-id": "req_x\nINFO fake line"})
    assert response.headers["x-request-id"] != GATEWAY["x-request-id"]
    assert response.headers["x-request-id"].startswith("req_")


def test_a_rejected_question_is_logged_with_its_reason(spy, capsys):
    with TestClient(main.app) as client:
        game = client.post("/games", headers=GATEWAY).json()["id"]
        capsys.readouterr()
        client.post(f"/games/{game}/ask", json={"suspect": "s1", "question": "?"}, headers=GATEWAY)
    [line] = [l for l in lines(capsys) if l["event"] == "request_refused"]
    assert line["status"] == 400 and line["reason"]


def test_a_call_without_the_gateways_secret_is_logged(capsys):
    with TestClient(main.app) as client:
        client.post("/games", headers={**GATEWAY, "x-internal-secret": "wrong"})
    [line] = [l for l in lines(capsys) if l["event"] == "request_refused"]
    assert line["status"] == 403


def test_a_whole_case_never_writes_the_solution_or_a_prompt(game, capsys):
    from test_game import play_the_scripted_case
    play_the_scripted_case(game)
    out = capsys.readouterr().out
    solution = json.loads(case.SOLUTION_FILE.read_text(encoding="utf-8"))
    assert json.dumps(solution) not in out and '"killer"' not in out
    assert "You are Victor Hale" not in out, "prompts go to the trace tool, never to the log"
