"""Stage 11: Quiz Showdown's logs. Every model call of a round carries the click's request ID; the key never."""
import json
import os

from fastapi.testclient import TestClient

import main

PLAYER = "AR-PLAYER01"
GATEWAY = {"x-internal-secret": os.environ["INTERNAL_SECRET"], "x-player-id": PLAYER,
           "x-request-id": "req_cccccccccccc"}


def lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")]


def test_the_six_model_calls_of_a_round_carry_the_request_id(capsys):
    with TestClient(main.app) as client:
        game = client.post("/games", json={"topic": "Space"}, headers=GATEWAY).json()["id"]
        capsys.readouterr()
        client.post(f"/games/{game}/next", headers=GATEWAY)
    calls = [l for l in lines(capsys) if l["event"] == "model_call"]
    assert {c["step"] for c in calls} == {"writer", "fact_checker", "host", "rookie", "professor", "joker"}
    assert {c["request_id"] for c in calls} == {"req_cccccccccccc"} and {c["player"] for c in calls} == {PLAYER}


def test_the_answer_key_is_never_written(capsys):
    with TestClient(main.app) as client:
        game = client.post("/games", json={"topic": "Space"}, headers=GATEWAY).json()["id"]
        client.post(f"/games/{game}/next", headers=GATEWAY)
    assert '"correct"' not in capsys.readouterr().out


def test_a_refused_answer_is_logged(capsys):
    with TestClient(main.app) as client:
        game = client.post("/games", json={"topic": "Space"}, headers=GATEWAY).json()["id"]
        client.post(f"/games/{game}/next", headers=GATEWAY)
        capsys.readouterr()
        client.post(f"/games/{game}/answer", json={"choice": 7}, headers=GATEWAY)
    [line] = [l for l in lines(capsys) if l["event"] == "request_refused"]
    assert line["status"] in (400, 422) and line["reason"]
