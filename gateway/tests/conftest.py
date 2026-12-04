import os
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or \
    "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()
os.environ["LLM_PROVIDER"] = "fake"
os.environ.pop("LLM_API_KEY", None)

import pytest

import db
import mailer

PASSWORD = "Correct-Horse-42"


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
