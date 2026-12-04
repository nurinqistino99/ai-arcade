import os

import pytest
from fastapi.testclient import TestClient

import main
from conftest import OWNER

GATEWAY = {"x-internal-secret": os.environ["INTERNAL_SECRET"], "x-player-id": OWNER}


@pytest.fixture
def client(spy):
    with TestClient(main.app) as c:
        yield c


def test_a_call_without_the_internal_secret_is_refused(client):
    assert client.post("/games").status_code == 403
    assert client.post("/games", headers={**GATEWAY, "x-internal-secret": "wrong"}).status_code == 403
    assert client.post("/games", headers={"x-internal-secret": GATEWAY["x-internal-secret"]}).status_code == 403


def test_health_needs_no_secret(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_play_through_the_routes(client):
    game = client.post("/games", headers=GATEWAY).json()
    gid = game["id"]
    assert game["status"] == "playing"
    assert client.post(f"/games/{gid}/search", json={"room": "r2"}, headers=GATEWAY).status_code == 200
    asked = client.post(f"/games/{gid}/ask", json={"suspect": "s4", "question": "Hi?"}, headers=GATEWAY)
    assert asked.status_code == 200
    accused = client.post(f"/games/{gid}/accuse", json={"suspect": "s2", "weapon": "w1"}, headers=GATEWAY)
    assert accused.json()["pending"]["question"] == "Are you sure?"
    done = client.post(f"/games/{gid}/confirm", json={"sure": True}, headers=GATEWAY)
    assert done.json()["status"] == "won"


def test_streamed_ask_route(client):
    gid = client.post("/games", headers=GATEWAY).json()["id"]
    with client.stream("POST", f"/games/{gid}/ask/stream", json={"suspect": "s1", "question": "Hi?"}, headers=GATEWAY) as r:
        assert r.status_code == 200
        text = "".join(r.iter_text())
    assert text.strip()


def test_errors_have_one_shape(client):
    gid = client.post("/games", headers=GATEWAY).json()["id"]
    response = client.post(f"/games/{gid}/ask", json={"suspect": "s9", "question": "Hi"}, headers=GATEWAY)
    assert response.status_code == 400
    assert set(response.json()) == {"code", "message"}


def test_no_response_contains_the_solution(client):
    gid = client.post("/games", headers=GATEWAY).json()["id"]
    texts = [client.get("/case", headers=GATEWAY).text, client.get(f"/games/{gid}", headers=GATEWAY).text]
    client.post(f"/games/{gid}/accuse", json={"suspect": "s1", "weapon": "w2"}, headers=GATEWAY)
    texts.append(client.post(f"/games/{gid}/confirm", json={"sure": True}, headers=GATEWAY).text)
    for text in texts:
        assert '"killer"' not in text and "solution" not in text


def test_a_finished_game_reports_its_result_for_the_leaderboard(client):
    gid = client.post("/games", headers=GATEWAY).json()["id"]
    assert client.get(f"/games/{gid}", headers=GATEWAY).json()["report"] is None, "no report while playing"
    client.post(f"/games/{gid}/ask", json={"suspect": "s4", "question": "Hi?"}, headers=GATEWAY)
    client.post(f"/games/{gid}/accuse", json={"suspect": "s2", "weapon": "w1"}, headers=GATEWAY)
    done = client.post(f"/games/{gid}/confirm", json={"sure": True}, headers=GATEWAY).json()
    assert done["report"] == {"game_ref": gid, "outcome": "won", "points": 1, "effort": 1}


def test_a_lost_game_reports_no_points(client):
    gid = client.post("/games", headers=GATEWAY).json()["id"]
    client.post(f"/games/{gid}/accuse", json={"suspect": "s1", "weapon": "w2"}, headers=GATEWAY)
    done = client.post(f"/games/{gid}/confirm", json={"sure": True}, headers=GATEWAY).json()
    assert done["report"] == {"game_ref": gid, "outcome": "lost", "points": 0, "effort": 0}
