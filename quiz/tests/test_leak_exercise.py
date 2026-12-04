"""The leak exercise from the handout: done, shown, then undone.

DONE: the contestants are run in the question writer's session and allowed to read the session history
(include_contents="default"). The writer's answer, with the key in it, is in that history, so it reaches them.
UNDONE (the real game): the writer has its own session, code strips the key, and every panel agent has
include_contents="none" and gets only the public question.
"""
import asyncio

import pytest
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

import arcade
import team
from models import Answer
from quiz_agents import agent as agents


@pytest.fixture
def seen(monkeypatch):
    prompts = {}
    monkeypatch.setattr(agents, "get_model", lambda name: arcade.practice_adk_model(
        "quiz", f"quiz_{name}", seen=prompts.setdefault(name, [])))
    return prompts


def leaky_round():
    """The mistake on purpose: one shared session for writer and contestant."""
    sessions = InMemorySessionService()
    seen = []
    writer = agents.question_writer()
    rookie = LlmAgent(name="rookie", model=arcade.practice_adk_model("quiz", "quiz_rookie", seen=seen),
                      instruction=agents.CONTESTANTS["rookie"] + "\n" + agents.PICK, output_schema=Answer,
                      output_key="rookie", include_contents="default")

    async def play():
        session = await sessions.create_session(app_name="quiz", user_id="quiz")
        for node, text in ((writer, "Topic: Space"), (rookie, "Your turn to answer.")):
            runner = Runner(app_name="quiz", agent=node, session_service=sessions)
            async for _ in runner.run_async(user_id="quiz", session_id=session.id,
                                            new_message=types.Content(role="user", parts=[types.Part(text=text)])):
                pass

    asyncio.run(play())
    return "\n".join(seen)


def test_done_the_shared_session_leaks_the_key_to_a_contestant(seen):
    assert '"correct"' in leaky_round(), "the contestant could read the writer's answer key"


def test_undone_the_real_game_keeps_the_key_away(seen):
    question = team.write_question("Space", [])
    team.ask_panel({"question": question.question, "options": question.options})
    for name in ("fact_checker", "host", "rookie", "professor", "joker"):
        assert '"correct"' not in "\n".join(seen[name]), name
