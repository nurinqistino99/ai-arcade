import os

import httpx
import pytest
from fastapi.testclient import TestClient

import config
import proxy
from fake_games import make_game

SECRET = os.environ["INTERNAL_SECRET"]
REAL_MAKE_CLIENT = proxy.make_client  # saved before the test fixture replaces it


def test_each_game_has_one_client_that_is_reused():
    # Making an httpx client loads the certificates and takes about a second on Windows,
    # so the gateway makes one per game and reuses it for every call.
    first = REAL_MAKE_CLIENT("quiz")
    assert REAL_MAKE_CLIENT("quiz") is first
    assert REAL_MAKE_CLIENT("kitchen") is not first
    proxy.CLIENTS.clear()


# --- allowed paths: anything not listed is 404 and never reaches a game ---

@pytest.mark.parametrize("game, path", [
    ("mystery", "games"), ("mystery", "games/abc123/ask"), ("mystery", "games/abc123/ask/stream"),
    ("mystery", "games/abc123/confirm"), ("mystery", "case"),
    ("kitchen", "orders"), ("kitchen", "orders/abc123"), ("kitchen", "allergens"),
    ("quiz", "topics"), ("quiz", "games/abc123/answer"), ("quiz", "games/abc123/finish"),
])
def test_listed_paths_are_allowed(game, path):
    assert proxy.allowed(game, path)


@pytest.mark.parametrize("game, path", [
    ("mystery", "docs"), ("mystery", "openapi.json"), ("mystery", "health"), ("mystery", "games/a/b/c/ask"),
    ("mystery", "games/../admin"), ("mystery", "games/abc/ask/"), ("kitchen", "games"), ("quiz", "orders"),
    ("chess", "games"), ("mystery", "games/" + "x" * 65), ("mystery", "games/abc%2F..%2Fx/ask"),
])
def test_anything_else_is_not_allowed(game, path):
    assert not proxy.allowed(game, path)


def test_an_unlisted_path_is_404_and_the_game_is_never_called(signed_in, games, monkeypatch):
    called = []
    monkeypatch.setattr(proxy, "make_client", lambda game: called.append(game))
    response = signed_in.get("/games/mystery/docs")
    assert response.status_code == 404 and response.json()["code"] == "not_found"
    assert called == []


# --- what is forwarded ---

def test_the_gateway_adds_the_player_and_the_secret(signed_in):
    me = signed_in.get("/me").json()
    echo = signed_in.post("/games/mystery/games/abc/ask", json={"suspect": "s1", "question": "Hi?"}).json()
    assert echo["game"] == "mystery" and echo["path"] == "games/abc/ask" and echo["method"] == "POST"
    assert echo["player"] == me["game_id"]
    assert '"question":"Hi?"' in echo["body"].replace(" ", "")


def test_the_page_cannot_choose_the_player_id(signed_in):
    me = signed_in.get("/me").json()
    echo = signed_in.get("/games/quiz/topics", headers={"x-player-id": "AR-SOMEONE", "x-internal-secret": "guess"}).json()
    assert echo["player"] == me["game_id"]


def test_only_the_needed_headers_reach_the_game(signed_in):
    echo = signed_in.get("/games/quiz/topics", headers={"x-secret-thing": "abc"}).json()
    assert "cookie" not in echo["headers"], "the player's session cookie stays in the gateway"
    assert "x-secret-thing" not in echo["headers"]
    assert "authorization" not in echo["headers"]


def test_query_strings_are_not_forwarded(signed_in):
    assert signed_in.get("/games/quiz/topics?admin=1").json()["query"] == ""


def test_a_huge_body_is_refused_before_it_is_forwarded(signed_in):
    response = signed_in.post("/games/mystery/games/abc/ask", content=b"x" * (proxy.MAX_BODY_BYTES + 1),
                              headers={"content-type": "application/json"})
    assert response.status_code == 413 and set(response.json()) == {"code", "message"}


# --- one error shape, whatever goes wrong ---

def test_a_game_error_is_passed_on_in_the_one_shape(signed_in):
    response = signed_in.post("/games/mystery/games/sad/ask", json={})
    assert response.status_code == 400
    assert response.json() == {"code": "bad_request", "message": "Ask a shorter question."}


def test_a_crash_inside_a_game_shows_no_internal_detail(signed_in):
    response = signed_in.post("/games/mystery/games/broken/ask", json={})
    assert response.status_code == 502 and response.json()["code"] == "game_error"
    assert "Traceback" not in response.text and "secret" not in response.text


def test_a_stopped_game_says_it_is_not_running_and_the_others_still_work(signed_in, games):
    games.stopped.add("kitchen")
    down = signed_in.get("/games/kitchen/allergens")
    assert down.status_code == 503 and down.json()["code"] == "game_unavailable"
    assert signed_in.get("/games/mystery/case").status_code == 200
    assert signed_in.get("/games/quiz/topics").status_code == 200


def test_a_slow_game_gives_a_timeout_message(signed_in, monkeypatch):
    monkeypatch.setattr(proxy, "TIMEOUT_SECONDS", 0.2)
    response = signed_in.post("/games/mystery/games/slow/ask", json={})
    assert response.status_code == 504 and response.json()["code"] == "game_timeout"


def test_the_story_streams_through_the_gateway(signed_in):
    with signed_in.stream("POST", "/games/mystery/games/abc/ask/stream", json={}) as response:
        assert response.status_code == 200
        assert "".join(response.iter_text()) == "I was in the library."


def test_game_answers_are_never_cached(signed_in):
    assert "no-store" in signed_in.get("/games/quiz/topics").headers["cache-control"]


# --- sign-in and limits run first ---

def test_signed_out_calls_never_reach_a_game(client, monkeypatch):
    called = []
    monkeypatch.setattr(proxy, "make_client", lambda game: called.append(game))
    assert client.get("/games/quiz/topics").status_code == 401
    assert called == []


def test_starting_games_has_its_own_hourly_limit(signed_in, clock):
    for _ in range(config.LIMITS["new_game"][0]):
        assert signed_in.post("/games/quiz/games", json={"topic": "Space"}).status_code == 200
    assert signed_in.post("/games/kitchen/orders", json={}).status_code == 429
    assert signed_in.get("/games/quiz/topics").status_code == 200, "other actions still work"


def test_the_daily_model_budget_counts_game_actions(signed_in, clock, monkeypatch):
    monkeypatch.setattr(config, "DAILY_MODEL_ACTIONS", 2)
    assert signed_in.post("/games/mystery/games/a/ask", json={}).status_code == 200
    assert signed_in.post("/games/mystery/games/a/ask", json={}).status_code == 200
    spent = signed_in.post("/games/mystery/games/a/ask", json={})
    assert spent.status_code == 429


# --- health ---

def test_health_shows_which_games_are_running(client, games):
    games.stopped.add("quiz")
    assert client.get("/health/games").json() == {"mystery": "up", "kitchen": "up", "quiz": "down"}


# --- the games trust only the gateway ---

def test_calling_a_game_directly_without_the_secret_is_403():
    with TestClient(make_game("kitchen")) as game:
        assert game.get("/orders").status_code == 403
        assert game.get("/orders", headers={"x-internal-secret": "wrong", "x-player-id": "AR-X"}).status_code == 403
        assert game.get("/orders", headers={"x-internal-secret": SECRET}).status_code == 403, "a player ID is needed too"
        assert game.get("/orders", headers={"x-internal-secret": SECRET, "x-player-id": "AR-X"}).status_code == 200
