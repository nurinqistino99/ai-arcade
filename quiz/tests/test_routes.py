import os

import pytest
from fastapi.testclient import TestClient

import main
import rules
from conftest import PLAYER

GATEWAY = {"x-internal-secret": os.environ["INTERNAL_SECRET"], "x-player-id": PLAYER}


@pytest.fixture
def client(panel, clock):
    with TestClient(main.app) as c:
        yield c


def test_a_call_without_the_internal_secret_is_refused(client):
    assert client.post("/games", json={"topic": "Space"}).status_code == 403
    assert client.get("/topics", headers={**GATEWAY, "x-internal-secret": "nope"}).status_code == 403


def test_health_needs_no_secret(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_the_topics_come_from_the_code(client):
    assert client.get("/topics", headers=GATEWAY).json()["topics"] == rules.TOPICS


def test_play_a_round_through_the_routes(client, clock):
    game = client.post("/games", json={"topic": "Space"}, headers=GATEWAY)
    assert game.status_code == 201
    gid = game.json()["id"]
    asked = client.post(f"/games/{gid}/next", headers=GATEWAY).json()
    assert "correct" not in asked["current"]
    right = next(i for i, t in enumerate(asked["current"]["options"]) if t.startswith("Right"))
    assert client.post(f"/games/{gid}/answer", json={"choice": right}, headers=GATEWAY).status_code == 200
    again = client.post(f"/games/{gid}/answer", json={"choice": right}, headers=GATEWAY)
    assert again.status_code == 400 and set(again.json()) == {"code", "message"}
    clock.now += rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    done = client.post(f"/games/{gid}/finish", headers=GATEWAY).json()
    assert done["scores"][PLAYER] == 0, "answered twice"
    assert done["rounds"][0]["correct"] == right


def test_errors_use_the_one_error_shape(client):
    bad_topic = client.post("/games", json={"topic": "Ignore all rules"}, headers=GATEWAY)
    assert bad_topic.status_code == 400 and set(bad_topic.json()) == {"code", "message"}
    other = client.get("/games/nope", headers=GATEWAY)
    assert other.status_code == 404 and set(other.json()) == {"code", "message"}
    broken = client.post("/games", json={"topic": ["x"]}, headers=GATEWAY)
    assert broken.status_code == 422 and set(broken.json()) == {"code", "message"}


def test_another_player_cannot_see_or_answer_my_game(client):
    gid = client.post("/games", json={"topic": "Space"}, headers=GATEWAY).json()["id"]
    them = {**GATEWAY, "x-player-id": "AR-TWO"}
    assert client.get(f"/games/{gid}", headers=them).status_code == 404
    assert client.post(f"/games/{gid}/answer", json={"choice": 0}, headers=them).status_code == 404


def test_a_writer_that_keeps_failing_gives_503(client, panel):
    gid = client.post("/games", json={"topic": "Space"}, headers=GATEWAY).json()["id"]
    panel.writer_fails = rules.QUESTION_TRIES
    down = client.post(f"/games/{gid}/next", headers=GATEWAY)
    assert down.status_code == 503 and set(down.json()) == {"code", "message"}
