import os

os.environ["LLM_PROVIDER"] = "fake"
os.environ["PHOENIX_COLLECTOR_ENDPOINT"] = ""  # tests never send traces, whatever .env says
os.environ.pop("LLM_API_KEY", None)
os.environ["INTERNAL_SECRET"] = "test-internal-secret-" + "z" * 20

import itertools

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

import games
import llm

OWNER = "AR-PLAYER01"
STRANGER = "AR-STRANGER"
SUSPECT_REPLY = "Hmm. I was where I said I was, detective, and that is all."


def make_spy(replies=(SUSPECT_REPLY,), fail=False):
    seen = []

    class Spy(GenericFakeChatModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            seen.append("\n".join(str(m.content) for m in messages))
            if fail:
                raise TimeoutError("the model did not answer")
            return super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)

    model = Spy(messages=itertools.cycle([AIMessage(content=r) for r in replies]))
    return model, seen


@pytest.fixture(autouse=True)
def fresh_save_file(tmp_path, monkeypatch):
    monkeypatch.setenv("MYSTERY_DB", str(tmp_path / "games.db"))
    games.close()
    yield tmp_path / "games.db"
    games.close()


@pytest.fixture
def spy(monkeypatch):
    model, seen = make_spy()
    monkeypatch.setattr(llm, "get_llm", lambda role=None: model)
    return seen


@pytest.fixture
def game(spy):
    return games.new_game(OWNER)["id"]
