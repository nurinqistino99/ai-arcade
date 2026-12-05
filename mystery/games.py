import sqlite3
import uuid
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

import case
import guard
import tracing
from arcade import setting
from graph import ModelDown, build_graph

ACTIONS = {"ask", "search", "files", "accuse"}
TALKING_NODES = {"interrogate", "consult_files"}
_graph = None
_connection = None


class GameError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def get_graph():
    global _graph, _connection
    if _graph is None:
        path = Path(setting("MYSTERY_DB", str(Path(__file__).parent / "saves" / "games.db")))
        path.parent.mkdir(parents=True, exist_ok=True)
        _connection = sqlite3.connect(path, check_same_thread=False)
        _graph = build_graph(SqliteSaver(_connection))
    return _graph


def close():
    global _graph, _connection
    if _connection is not None:
        _connection.close()
    _graph, _connection = None, None


def thread(game_id):
    return {"configurable": {"thread_id": game_id}}


def snapshot(game_id, owner):
    state = get_graph().get_state(thread(game_id))
    if not state.values or state.values.get("owner") != owner:
        raise GameError("There is no game with that ID.", 404)
    return state


def pending(state):
    for task in state.tasks:
        for waiting in task.interrupts:
            return waiting.value
    return None


def public_view(game_id, state):
    values = state.values
    return {
        "id": game_id,
        "title": case.PUBLIC["title"],
        "status": values["status"],
        "history": values.get("history", []),
        # Each found clue with the room it was found in (the player searched that room, so it is no secret).
        "clues": [{"id": c, "text": t, "room": case.CLUE_ROOMS[c]}
                  for c, t in zip(values.get("clues", []), case.clue_texts(values.get("clues", [])))],
        "searched": values.get("searched", []),
        "questions_left": max(0, case.MAX_QUESTIONS - values.get("questions_used", 0)),
        "pending": pending(state),
        "accused": values.get("accused"),
        "report": report(game_id, values),
    }


def report(game_id, values):
    """What the gateway records on the leaderboard once the case is closed: solved or not, and questions used."""
    if values["status"] not in ("won", "lost"):
        return None
    return {"game_ref": game_id, "outcome": values["status"], "points": 1 if values["status"] == "won" else 0,
            "effort": values.get("questions_used", 0)}


def clean_question(text):
    try:
        return guard.clean_input(text, case.MAX_QUESTION_LENGTH)
    except guard.BadInput as problem:
        raise GameError(str(problem))


def pick(table, key, what):
    if key not in table:
        raise GameError(f"There is no {what} with that ID.")
    return key


def check(turn, state):
    values = state.values
    if values["status"] != "playing":
        raise GameError("This game is finished.", 409)
    if pending(state):
        raise GameError("Answer the question first: Are you sure?", 409)
    action = turn.get("action")
    if action not in ACTIONS:
        raise GameError("That action does not exist.")
    if action in ("ask", "files") and values.get("questions_used", 0) >= case.MAX_QUESTIONS:
        raise GameError("You have no questions left. Search a room or make your accusation.", 409)
    if action in ("ask", "files") and not guard.within_budget(values.get("questions_used", 0),
                                                              values.get("tokens_used", 0)):
        raise GameError("This case has used its model budget. Search a room or make your accusation.", 409)
    if action == "ask":
        return {"action": action, "suspect": pick(case.SUSPECTS, turn.get("suspect"), "suspect"),
                "question": clean_question(turn.get("question"))}
    if action == "files":
        return {"action": action, "question": clean_question(turn.get("question"))}
    if action == "search":
        return {"action": action, "room": pick(case.ROOMS, turn.get("room"), "room")}
    return {"action": action, "suspect": pick(case.SUSPECTS, turn.get("suspect"), "suspect"),
            "weapon": pick(case.WEAPONS, turn.get("weapon"), "object")}


def run(game_id, payload):
    try:
        with tracing.trace("mystery.move", session_id=game_id):  # one trace per move, every prompt inside
            get_graph().invoke(payload, thread(game_id))
    except ModelDown:
        raise GameError("The suspect is not answering right now. Please try again.", 503)


def new_game(owner):
    game_id = uuid.uuid4().hex
    run(game_id, {"turn": {"action": "start", "owner": owner}})
    return view(game_id, owner)


def view(game_id, owner):
    return public_view(game_id, snapshot(game_id, owner))


def act(game_id, owner, turn):
    run(game_id, {"turn": check(turn, snapshot(game_id, owner))})
    return view(game_id, owner)


def confirm(game_id, owner, sure):
    if not pending(snapshot(game_id, owner)):
        raise GameError("There is no accusation waiting for an answer.", 409)
    run(game_id, Command(resume=sure is True))
    return view(game_id, owner)


def stream_ask(game_id, owner, turn):
    checked = check(turn, snapshot(game_id, owner))
    if checked["action"] not in ("ask", "files"):
        raise GameError("Only questions can be streamed.")

    def words():
        with tracing.trace("mystery.move", session_id=game_id):
            for chunk, meta in get_graph().stream({"turn": checked}, thread(game_id), stream_mode="messages"):
                if meta.get("langgraph_node") in TALKING_NODES and chunk.content:
                    yield chunk.content

    return words()
