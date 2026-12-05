"""Stage 11: the gateway's logs. One request ID per click, passed on to the game; no secret in any line."""
import json
import os

import logs
from conftest import PASSWORD, SIGN_UP


def lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")]


def test_every_answer_carries_a_new_request_id(client):
    first, second = client.get("/health"), client.get("/health")
    assert logs.valid_request_id(first.headers["x-request-id"])
    assert first.headers["x-request-id"] != second.headers["x-request-id"]


def test_the_gateway_makes_its_own_request_id_and_never_takes_one_from_the_browser(client):
    response = client.get("/health", headers={"X-Request-ID": "req_000000000000"})
    assert response.headers["x-request-id"] != "req_000000000000"


def test_the_same_request_id_is_sent_on_to_the_game(signed_in):
    response = signed_in.post("/games/mystery/games/abc/ask", json={"suspect": "s1", "question": "Hi?"})
    assert response.json()["headers"]["x-request-id"] == response.headers["x-request-id"]


def test_one_line_per_request_with_the_player_game_id_and_never_the_email(signed_in, capsys):
    me = signed_in.get("/me").json()
    capsys.readouterr()
    response = signed_in.post("/games/quiz/games", json={"topic": "Space"})
    [line] = [l for l in lines(capsys) if l["event"] == "request"]
    assert line["service"] == "gateway" and line["request_id"] == response.headers["x-request-id"]
    assert line["player"] == me["game_id"] and line["path"] == "/games/quiz/games" and line["status"] == 200
    assert line["outcome"] == "ok" and "latency_ms" in line


def test_signing_up_and_in_never_writes_the_password_email_or_tokens(client, capsys):
    client.post("/auth/register", json=SIGN_UP)
    client.post("/auth/login", json={"email": SIGN_UP["email"], "password": "Wrong-Password-1"})
    login = client.post("/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    out = capsys.readouterr().out
    assert PASSWORD not in out and "Wrong-Password-1" not in out and SIGN_UP["email"] not in out
    for cookie in login.cookies.values():
        assert cookie not in out
    assert os.environ["INTERNAL_SECRET"] not in out and os.environ["JWT_SECRET"] not in out


def test_a_refusal_is_logged_with_its_reason(client, capsys):
    client.post("/auth/register", json=SIGN_UP)
    capsys.readouterr()
    client.post("/auth/login", json={"email": SIGN_UP["email"], "password": "Wrong-Password-1"})
    [line] = [l for l in lines(capsys) if l["event"] == "request_refused"]
    assert line["status"] == 401 and line["outcome"] == "rejected" and line["reason"] and line["level"] == "WARNING"


def test_a_rate_limit_hit_is_logged_without_who_hit_it(client, capsys, monkeypatch):
    import config
    monkeypatch.setitem(config.LIMITS, "login", (1, 60))
    for _ in range(2):
        client.post("/auth/login", json={"email": SIGN_UP["email"], "password": "Wrong-Password-1"})
    hits = [l for l in lines(capsys) if l["event"] == "rate_limited"]
    assert hits and hits[0]["limit"] == "login"
    assert SIGN_UP["email"] not in json.dumps(hits)
