import base64
import json
import re
import time

import jwt
import pytest
from fastapi import HTTPException

import accounts
import config
import security
from arcade import setting
from conftest import PASSWORD, SIGN_UP


def b64(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def access_cookie(client):
    return client.cookies.get(security.ACCESS_COOKIE)


def me_with(client, token):
    client.cookies.clear()
    return client.get("/me", headers={"Cookie": f"{security.ACCESS_COOKIE}={token}"})


def player(session):
    return accounts.register(session, SIGN_UP["email"], SIGN_UP["username"], PASSWORD, PASSWORD)


# --- what goes inside the token ---

def test_access_token_holds_only_the_agreed_claims(session):
    user = player(session)
    claims = jwt.decode(security.make_access_token(user), options={"verify_signature": False})
    assert set(claims) == {"sub", "iat", "exp", "jti", "role", "ver"}
    assert claims["sub"] == str(user.id) and claims["role"] == "player" and claims["ver"] == 0
    assert claims["exp"] - claims["iat"] == config.ACCESS_MINUTES * 60
    assert user.email not in json.dumps(claims)


def test_every_token_has_its_own_id(session):
    user = player(session)
    first = jwt.decode(security.make_access_token(user), options={"verify_signature": False})
    second = jwt.decode(security.make_access_token(user), options={"verify_signature": False})
    assert first["jti"] != second["jti"]


def test_a_good_token_is_read(session):
    user = player(session)
    assert security.read_token(security.make_access_token(user))["sub"] == str(user.id)


# --- tokens that must be refused ---

def test_tampered_token_is_refused(session):
    user = player(session)
    header, payload, signature = security.make_access_token(user).split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=="))
    claims["role"] = "admin"
    with pytest.raises(HTTPException) as refused:
        security.read_token(f"{header}.{b64(claims)}.{signature}")
    assert refused.value.status_code == 401


def test_token_signed_with_another_secret_is_refused(session):
    user = player(session)
    claims = jwt.decode(security.make_access_token(user), options={"verify_signature": False})
    forged = jwt.encode(claims, "someone-elses-secret-" + "y" * 40, algorithm="HS256")
    with pytest.raises(HTTPException):
        security.read_token(forged)


def test_token_with_algorithm_none_is_refused(session):
    user = player(session)
    claims = jwt.decode(security.make_access_token(user), options={"verify_signature": False})
    unsigned = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}."
    with pytest.raises(HTTPException):
        security.read_token(unsigned)


def test_token_from_five_minutes_after_expiry_is_refused():
    started = int(time.time()) - (config.ACCESS_MINUTES + 5) * 60
    claims = {"sub": "1", "iat": started, "exp": started + config.ACCESS_MINUTES * 60, "jti": "x", "role": "player", "ver": 0}
    old = jwt.encode(claims, setting("JWT_SECRET"), algorithm=config.JWT_ALGORITHM)
    with pytest.raises(HTTPException) as refused:
        security.read_token(old)
    assert refused.value.detail == security.SIGN_IN_AGAIN


def test_token_without_jti_is_refused():
    claims = {"sub": "1", "exp": int(time.time()) + 60}
    with pytest.raises(HTTPException):
        security.read_token(jwt.encode(claims, setting("JWT_SECRET"), algorithm="HS256"))


def test_short_signing_secret_is_refused(session, monkeypatch):
    user = player(session)
    monkeypatch.setenv("JWT_SECRET", "too-short")
    with pytest.raises(RuntimeError, match="at least 32"):
        security.make_access_token(user)


# --- cookies ---

def test_sign_in_sets_safe_cookies(client):
    client.post("/auth/register", json=SIGN_UP)
    response = client.post("/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 2
    for cookie in cookies:
        assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=" in cookie
    assert "access_token" not in response.text and "refresh" not in response.text


def test_me_shows_the_signed_in_player_without_private_fields(signed_in):
    body = signed_in.get("/me").json()
    assert body["username"] == "nurin" and body["game_id"].startswith("AR-")
    assert "email" not in body and "password_hash" not in body


def test_signed_out_call_is_refused(client):
    assert client.get("/me").status_code == 401


@pytest.mark.parametrize("path", ["/games/mystery/games", "/games/kitchen/orders", "/games/quiz/games"])
def test_signed_out_call_to_any_game_returns_401(client, path):
    response = client.post(path, json={})
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


# --- revocation ---

def test_signed_out_token_is_cancelled(signed_in):
    old = access_cookie(signed_in)
    assert signed_in.post("/auth/logout").status_code == 200
    assert access_cookie(signed_in) is None
    assert me_with(signed_in, old).status_code == 401


def test_sign_out_everywhere_cancels_every_token(signed_in):
    old = access_cookie(signed_in)
    assert signed_in.post("/auth/logout-all").status_code == 200
    assert me_with(signed_in, old).status_code == 401


def test_revoke_player_cancels_existing_access_tokens(signed_in, session):
    old = access_cookie(signed_in)
    user_id = int(jwt.decode(old, options={"verify_signature": False})["sub"])
    security.revoke_player(session, user_id)
    assert me_with(signed_in, old).status_code == 401


def test_after_a_password_reset_the_old_session_no_longer_works(signed_in, outbox):
    old = access_cookie(signed_in)
    assert me_with(signed_in, old).status_code == 200
    signed_in.post("/auth/forgot", json={"email": SIGN_UP["email"]})
    token = re.search(r"#token=([A-Za-z0-9_\-]+)", outbox[0]["body"]).group(1)
    reset = {"token": token, "password": "Brand-New-Pass-7", "password_again": "Brand-New-Pass-7"}
    assert signed_in.post("/auth/reset", json=reset).status_code == 200
    assert me_with(signed_in, old).status_code == 401


def test_deleted_player_token_is_refused(signed_in):
    old = access_cookie(signed_in)
    assert signed_in.post("/account/delete", json={"password": PASSWORD}).status_code == 200
    assert me_with(signed_in, old).status_code == 401


# --- refresh token rotation ---

def test_refresh_gives_a_new_pair_and_stores_only_hashes(signed_in, session):
    old_refresh = signed_in.cookies.get(security.REFRESH_COOKIE)
    assert signed_in.post("/auth/refresh").status_code == 200
    new_refresh = signed_in.cookies.get(security.REFRESH_COOKIE)
    assert new_refresh and new_refresh != old_refresh
    stored = " ".join(row.token_hash for row in session.query(security.RefreshToken))
    assert old_refresh not in stored and new_refresh not in stored
    assert signed_in.get("/me").status_code == 200


def test_reused_refresh_token_is_treated_as_theft(signed_in):
    stolen = signed_in.cookies.get(security.REFRESH_COOKIE)
    signed_in.post("/auth/refresh")
    fresh = signed_in.cookies.get(security.REFRESH_COOKIE)
    signed_in.cookies.clear()
    thief = signed_in.post("/auth/refresh", headers={"Cookie": f"{security.REFRESH_COOKIE}={stolen}"})
    assert thief.status_code == 401
    signed_in.cookies.clear()
    owner = signed_in.post("/auth/refresh", headers={"Cookie": f"{security.REFRESH_COOKIE}={fresh}"})
    assert owner.status_code == 401, "the whole family ends when an old token comes back"


def test_refresh_token_dies_after_sign_out_everywhere(signed_in):
    refresh = signed_in.cookies.get(security.REFRESH_COOKIE)
    signed_in.post("/auth/logout-all")
    signed_in.cookies.clear()
    response = signed_in.post("/auth/refresh", headers={"Cookie": f"{security.REFRESH_COOKIE}={refresh}"})
    assert response.status_code == 401


# --- account changes behind sign-in ---

def test_change_password_route_needs_the_current_password(signed_in):
    body = {"current_password": "Wrong-Password-1", "password": "Brand-New-Pass-7", "password_again": "Brand-New-Pass-7"}
    assert signed_in.post("/account/password", json=body).status_code == 403
    body["current_password"] = PASSWORD
    assert signed_in.post("/account/password", json=body).status_code == 200


def test_change_username_route(signed_in):
    body = {"current_password": PASSWORD, "username": "detective"}
    assert signed_in.post("/account/username", json=body).json()["username"] == "detective"
