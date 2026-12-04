"""Phase 10: play through every gateway route and scan every response for things that must never leave the server."""
import os

import pytest

import config
from conftest import PASSWORD

OTHER = {"email": "bella.secret@example.com", "username": "bella", "password": "Bella-Password-77",
         "password_again": "Bella-Password-77"}
ME = {"email": "amir.private@example.com", "username": "amir", "password": PASSWORD, "password_again": PASSWORD}


@pytest.fixture
def seen(client, outbox, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-test-key-that-must-never-appear")
    responses = []
    keep = responses.append

    keep(client.get("/health"))
    keep(client.get("/health/games"))
    keep(client.post("/auth/register", json=OTHER))
    keep(client.post("/auth/register", json=ME))
    keep(client.post("/auth/register", json=ME))                                   # taken
    keep(client.post("/auth/login", json={"email": ME["email"], "password": "Wrong-Password-1"}))
    keep(client.post("/auth/login", json={"email": ME["email"], "password": PASSWORD}))
    keep(client.get("/me"))
    keep(client.post("/auth/refresh"))
    keep(client.post("/auth/forgot", json={"email": OTHER["email"]}))
    keep(client.post("/auth/forgot", json={"email": "nobody@example.com"}))
    keep(client.post("/auth/reset", json={"token": "not-a-token", "password": "New-Password-123",
                                          "password_again": "New-Password-123"}))
    keep(client.get("/games/quiz/topics"))
    keep(client.post("/games/mystery/games/abc/ask", json={"suspect": "s1", "question": "Hi?"}))
    keep(client.post("/games/mystery/games/sad/ask", json={}))
    keep(client.post("/games/mystery/games/broken/ask", json={}))
    keep(client.get("/games/mystery/docs"))
    keep(client.post("/games/quiz/games/q1/finish",
                     json={"game_says": {"game_ref": "q1", "outcome": "finished", "points": 30, "effort": 5}}))
    for game in config.GAMES:
        keep(client.get(f"/leaderboard/{game}"))
    keep(client.get("/leaderboard/chess"))
    keep(client.post("/account/username", json={"username": "amir_two", "password": PASSWORD}))
    keep(client.post("/account/password", json={"password": "wrong", "new_password": "x", "new_password_again": "x"}))
    keep(client.post("/auth/register", json={"email": "x"}))                       # 422
    keep(client.post("/auth/logout"))
    keep(client.get("/me"))                                                        # 401 after sign-out
    return responses


def secrets():
    return {
        "a password": [PASSWORD, OTHER["password"]],
        "a password hash": ["$argon2"],
        "an email": [OTHER["email"], ME["email"]],
        "a server secret": [os.environ["JWT_SECRET"], os.environ["INTERNAL_SECRET"]],
        "a model key": ["sk-test-key-that-must-never-appear"],
        "internal error text": ["Traceback", "secret internal detail"],
    }


def test_no_response_body_or_header_contains_a_secret(seen):
    for response in seen:
        headers = {k: v for k, v in response.headers.items() if k.lower() != "set-cookie"}
        text = response.text + str(headers)
        for what, values in secrets().items():
            for value in values:
                assert value not in text, f"{what} in {response.request.method} {response.request.url.path}"


def test_every_response_says_do_not_store(seen):
    for response in seen:
        assert "no-store" in response.headers.get("cache-control", ""), response.request.url.path


def test_session_cookies_are_httponly_secure_and_samesite(seen):
    cookies = [h for r in seen for h in r.headers.get_list("set-cookie")]
    assert cookies, "sign-in set cookies"
    for cookie in cookies:
        lowered = cookie.lower()
        assert "httponly" in lowered and "secure" in lowered and "samesite=" in lowered, cookie


def test_no_secret_is_ever_put_in_a_url(seen):
    for response in seen:
        assert not response.request.url.query, response.request.url
    for response in seen:
        location = response.headers.get("location", "")
        assert "token" not in location.lower()
