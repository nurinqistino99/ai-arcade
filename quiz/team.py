import asyncio
import threading
import time

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

import guard
import llm
from models import Answer, HostLine, Question
from quiz_agents import agent as agents
from recorder import record

APP = "quiz"
TRIES = 2
SHAPES = {"writer": Question, "fact_checker": Answer, "host": HostLine,
          "rookie": Answer, "professor": Answer, "joker": Answer}
PANEL = ["fact_checker", "host", *agents.CONTESTANTS]


class BadAnswer(Exception):
    pass


# Tokens used by the runs of one engine call (one thread), so the game can add them to its budget.
_meter = threading.local()


def start_meter():
    _meter.tokens = 0


def spent_tokens():
    return getattr(_meter, "tokens", 0)


def checked(name, output):
    """Every agent's answer goes through the harness. An unreadable one (None) means: try the run once more."""
    answer = guard.validate(output, SHAPES[name], llm.GAME)
    if answer is None:
        raise ValueError(f"{name} did not answer in the agreed shape")
    return answer


async def run_once(node, text):
    # A new session service and session for every run, so no run can read another run's history.
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name=APP, user_id=APP)
    runner = Runner(app_name=APP, agent=node, session_service=sessions)
    usage = {}
    message = types.Content(role="user", parts=[types.Part(text=text)])
    async for event in runner.run_async(user_id=APP, session_id=session.id, new_message=message):
        if event.author in SHAPES and event.usage_metadata:
            used = event.usage_metadata
            usage[event.author] = (used.prompt_token_count or 0, used.candidates_token_count or 0)
    # Each agent saves its answer in the session state under its output_key (its own name).
    finished = await sessions.get_session(app_name=APP, user_id=APP, session_id=session.id)
    return {name: finished.state.get(name) for name in SHAPES}, usage


def run(node, text, names):
    problem = None
    for attempt in range(TRIES):
        started = time.time()
        try:
            outputs, usage = asyncio.run(run_once(node, text))
            answers = {name: checked(name, outputs[name]) for name in names}
        except Exception as error:  # a model error, a timeout or an answer in the wrong shape
            problem = error
            for name in names:
                record(llm.GAME, name, started, 0, 0, llm.name_for(name), outcome="failed", retries=attempt)
            continue
        for name in names:
            tokens_in, tokens_out = usage.get(name, (0, 0))
            _meter.tokens = spent_tokens() + tokens_in + tokens_out
            record(llm.GAME, name, started, tokens_in, tokens_out, llm.name_for(name), retries=attempt)
        return answers
    raise BadAnswer(f"{', '.join(names)} did not answer in the agreed shape") from problem


def write_question(topic, asked):
    already = "\n".join(f"- {question}" for question in asked) or "- none yet"
    text = f"Topic: {topic}\nAlready asked (do not repeat these):\n{already}"
    return run(agents.question_writer(), text, ["writer"])["writer"]


def ask_panel(question):
    options = "\n".join(f"{number}) {option}" for number, option in enumerate(question["options"]))
    text = f"Question: {question['question']}\nOptions:\n{options}"
    return run(agents.panel(), text, PANEL)
