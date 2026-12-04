import pytest
from fastapi import HTTPException

import config
import limits
from conftest import PASSWORD, SIGN_UP

WRONG = {"email": SIGN_UP["email"], "password": "Wrong-Password-1"}


def test_six_wrong_passwords_the_sixth_gets_429_then_works_after_the_wait(client, clock):
    client.post("/auth/register", json=SIGN_UP)
    size, window = config.LIMITS["login"]
    for _ in range(size):
        assert client.post("/auth/login", json=WRONG).status_code == 401
    blocked = client.post("/auth/login", json=WRONG)
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "too_many_requests"
    wait = int(blocked.headers["Retry-After"])
    assert 1 <= wait <= window
    clock.now += wait
    right = client.post("/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    assert right.status_code == 200


def test_the_right_password_is_also_blocked_while_the_limit_holds(client, clock):
    client.post("/auth/register", json=SIGN_UP)
    for _ in range(config.LIMITS["login"][0]):
        client.post("/auth/login", json=WRONG)
    right = client.post("/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    assert right.status_code == 429


def test_take_counts_inside_a_sliding_window(clock):
    for _ in range(3):
        limits.take("forgot", "1.2.3.4")
    with pytest.raises(HTTPException) as refused:
        limits.take("forgot", "1.2.3.4")
    assert refused.value.status_code == 429
    assert refused.value.headers["Retry-After"] == str(config.LIMITS["forgot"][1])
    clock.now += 1800
    with pytest.raises(HTTPException) as still:
        limits.take("forgot", "1.2.3.4")
    assert still.value.headers["Retry-After"] == "1800"
    clock.now += 1800
    limits.take("forgot", "1.2.3.4")


def test_each_who_has_its_own_count(clock):
    for _ in range(3):
        limits.take("forgot", "1.2.3.4")
    limits.take("forgot", "5.6.7.8")


def test_refused_requests_do_not_extend_the_wait(clock):
    for _ in range(3):
        limits.take("forgot", "1.2.3.4")
    for _ in range(10):
        with pytest.raises(HTTPException):
            limits.take("forgot", "1.2.3.4")
    clock.now += config.LIMITS["forgot"][1]
    limits.take("forgot", "1.2.3.4")


def test_unknown_rule_is_a_programming_error():
    with pytest.raises(KeyError):
        limits.take("no_such_rule", "x")


def test_redis_keys_do_not_hold_the_email(fake_redis, clock):
    limits.take("login", "1.2.3.4" + SIGN_UP["email"])
    assert all(SIGN_UP["email"] not in key for key in fake_redis.keys("*"))


def test_sign_up_is_limited_by_ip(client, clock):
    size = config.LIMITS["register"][0]
    for n in range(size):
        body = {**SIGN_UP, "email": f"p{n}@example.com", "username": f"player_{n}"}
        assert client.post("/auth/register", json=body).status_code == 201
    extra = {**SIGN_UP, "email": "late@example.com", "username": "late_one"}
    assert client.post("/auth/register", json=extra).status_code == 429


def test_forgot_password_is_limited(client, clock, outbox):
    for _ in range(config.LIMITS["forgot"][0]):
        assert client.post("/auth/forgot", json={"email": "x@example.com"}).status_code == 200
    assert client.post("/auth/forgot", json={"email": "x@example.com"}).status_code == 429


def test_game_actions_are_limited_by_player(signed_in, clock):
    size = config.LIMITS["action"][0]
    for _ in range(size):
        assert signed_in.post("/games/quiz/games", json={}).status_code != 429
    blocked = signed_in.post("/games/quiz/games", json={})
    assert blocked.status_code == 429 and "Retry-After" in blocked.headers


def test_x_forwarded_for_from_an_unknown_sender_is_ignored(client, clock):
    client.post("/auth/register", json=SIGN_UP)
    for n in range(config.LIMITS["login"][0]):
        client.post("/auth/login", json=WRONG, headers={"X-Forwarded-For": f"10.0.0.{n}"})
    blocked = client.post("/auth/login", json=WRONG, headers={"X-Forwarded-For": "10.0.0.99"})
    assert blocked.status_code == 429


def test_x_forwarded_for_from_our_own_proxy_is_believed(client, clock, monkeypatch):
    monkeypatch.setattr(limits, "TRUSTED_PROXIES", {"testclient"})
    client.post("/auth/register", json=SIGN_UP)
    for _ in range(config.LIMITS["login"][0]):
        client.post("/auth/login", json=WRONG, headers={"X-Forwarded-For": "10.0.0.1"})
    other = client.post("/auth/login", json=WRONG, headers={"X-Forwarded-For": "10.0.0.2"})
    assert other.status_code == 401


def test_daily_model_budget(clock, monkeypatch):
    monkeypatch.setattr(config, "DAILY_MODEL_ACTIONS", 3)
    for _ in range(3):
        limits.take_daily_model_action(7)
    with pytest.raises(HTTPException) as refused:
        limits.take_daily_model_action(7)
    assert refused.value.status_code == 429
    assert "today" in refused.value.detail
    limits.take_daily_model_action(8)
    clock.now += 24 * 3600
    limits.take_daily_model_action(7)
