import logging
import re

import pytest
from fastapi.testclient import TestClient

import main
from conftest import PASSWORD

SIGN_UP = {"email": "nurin@example.com", "username": "nurin", "password": PASSWORD, "password_again": PASSWORD}


@pytest.fixture
def client(session):
    with TestClient(main.app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_route_returns_only_public_fields(client):
    response = client.post("/auth/register", json=SIGN_UP)
    assert response.status_code == 201
    assert set(response.json()) == {"username", "game_id"}


def test_register_route_turns_rule_breaks_into_one_error_shape(client):
    response = client.post("/auth/register", json={**SIGN_UP, "password": "short", "password_again": "short"})
    assert response.status_code == 400
    assert response.json()["code"] == "bad_request"
    assert "at least" in response.json()["message"]


def test_duplicate_sign_up_route_gives_409(client):
    client.post("/auth/register", json=SIGN_UP)
    response = client.post("/auth/register", json={**SIGN_UP, "email": "NURIN@EXAMPLE.COM", "username": "x_y_z"})
    assert response.status_code == 409


def test_login_route_gives_one_message_for_both_mistakes(client):
    client.post("/auth/register", json=SIGN_UP)
    wrong = client.post("/auth/login", json={"email": "nurin@example.com", "password": "Wrong-Password-1"})
    unknown = client.post("/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_forgot_route_always_gives_the_same_answer(client, outbox):
    client.post("/auth/register", json=SIGN_UP)
    known = client.post("/auth/forgot", json={"email": "nurin@example.com"})
    unknown = client.post("/auth/forgot", json={"email": "nobody@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json() == {"message": "If that email has an account, a link is on its way."}
    assert len(outbox) == 1


def test_reset_route_works_once(client, outbox):
    client.post("/auth/register", json=SIGN_UP)
    client.post("/auth/forgot", json={"email": "nurin@example.com"})
    token = re.search(r"#token=([A-Za-z0-9_\-]+)", outbox[0]["body"]).group(1)
    body = {"token": token, "password": "Brand-New-Pass-7", "password_again": "Brand-New-Pass-7"}
    assert client.post("/auth/reset", json=body).status_code == 200
    assert client.post("/auth/reset", json=body).status_code == 400


def test_password_and_hash_never_appear_in_any_response_or_log(client, outbox, caplog):
    caplog.set_level(logging.DEBUG)
    responses = [
        client.post("/auth/register", json=SIGN_UP),
        client.post("/auth/login", json={"email": "nurin@example.com", "password": PASSWORD}),
        client.post("/auth/login", json={"email": "nurin@example.com", "password": "Wrong-Password-1"}),
        client.post("/auth/forgot", json={"email": "nurin@example.com"}),
    ]
    for response in responses:
        assert PASSWORD not in response.text
        assert "$argon2" not in response.text
        assert "password_hash" not in response.text
    assert PASSWORD not in caplog.text
    assert "Wrong-Password-1" not in caplog.text
