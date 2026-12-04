import os
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or \
    "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()
os.environ["LLM_PROVIDER"] = "fake"
os.environ.pop("LLM_API_KEY", None)
os.environ["JWT_SECRET"] = "test-only-secret-" + "x" * 40
os.environ["REDIS_URL"] = "redis://127.0.0.1:1/0"
os.environ["TRUSTED_PROXIES"] = ""
os.environ["INTERNAL_SECRET"] = "test-internal-secret-" + "g" * 20

import fakeredis
import pytest
from fastapi.testclient import TestClient

import httpx

import db
import limits
import mailer
import proxy
from fake_games import make_game

PASSWORD = "Correct-Horse-42"
SIGN_UP = {"email": "nurin@example.com", "username": "nurin", "password": PASSWORD, "password_again": PASSWORD}


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    server = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(limits, "client", server)
    return server


@pytest.fixture
def clock(monkeypatch):
    fake = Clock()
    monkeypatch.setattr(limits, "clock", fake)
    return fake


@pytest.fixture
def session():
    db.Base.metadata.drop_all(db.engine)
    db.Base.metadata.create_all(db.engine)
    with db.SessionLocal() as s:
        yield s


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send", lambda to, subject, body: sent.append({"to": to, "subject": subject, "body": body}))
    return sent


@pytest.fixture
def client(session):
    import main
    with TestClient(main.app, base_url="https://testserver") as c:
        yield c


@pytest.fixture
def signed_in(client):
    client.post("/auth/register", json=SIGN_UP)
    response = client.post("/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    assert response.status_code == 200
    return client


@pytest.fixture(autouse=True)
def games(monkeypatch):
    """Every game runs in-process. A test can stop one: games.stopped.add("kitchen")."""
    apps = {name: make_game(name) for name in proxy.SERVICES}

    class Games:
        stopped = set()

    def make_client(game):
        if game in Games.stopped:
            return httpx.AsyncClient(base_url="http://127.0.0.1:1", timeout=proxy.TIMEOUT_SECONDS)
        transport = httpx.ASGITransport(app=apps[game])
        return httpx.AsyncClient(transport=transport, base_url="http://game", timeout=proxy.TIMEOUT_SECONDS)

    Games.stopped = set()
    monkeypatch.setattr(proxy, "make_client", make_client)
    return Games
