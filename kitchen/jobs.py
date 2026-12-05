import re
import threading
import time
import uuid

import guard
import logs
import rules
from flow import CookingFlow, run_order

MAX_JOB_SECONDS = 180
MAX_ITEMS = 30
MAX_ITEM_LENGTH = 60
FAILED = "The kitchen had a problem and nothing was served. Please try again."

_lock = threading.Lock()
JOBS = {}
RUNNING = {}


class JobError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


class Job:
    def __init__(self, player, order):
        self.id = uuid.uuid4().hex
        self.player = player
        self.order = order
        self.flow = CookingFlow()
        self.request_id = logs.current_request_id()  # the click that started the order, for its log lines
        self.started = time.monotonic()
        self.status = "running"
        self.done = threading.Event()


def check_order(order):
    items = order.get("ingredients") or []
    if isinstance(items, str):
        items = re.split(r"[,\n]", items)  # a list typed on one line: "rice, egg, carrot"
    if len(items) > MAX_ITEMS:
        raise JobError(f"Type at most {MAX_ITEMS} items.")
    servings = order.get("servings", 2)
    if not isinstance(servings, int) or not 1 <= servings <= rules.MAX_SERVINGS:
        raise JobError(f"Servings must be between 1 and {rules.MAX_SERVINGS}.")
    try:
        allergies = rules.clean_allergies(order.get("allergies") or [])
    except rules.BadOrder as problem:
        raise JobError(str(problem))
    return {"ingredients": cleaned_items(items), "allergies": allergies, "servings": servings}


def cleaned_items(items):
    """Every typed item goes through the harness: control characters out, spaces collapsed, cut to the limit."""
    kept = []
    for item in items:
        try:
            kept.append(guard.clean_input(item, MAX_ITEM_LENGTH))
        except guard.BadInput:
            continue  # an empty or one-letter item is simply left out
    return kept


def refresh(job):
    if job.status == "running" and time.monotonic() - job.started >= MAX_JOB_SECONDS:
        job.status = "failed"
        release(job)


def release(job):
    if RUNNING.get(job.player) == job.id:
        del RUNNING[job.player]


def cook(job):
    try:
        with logs.request_context(job.request_id, job.player):
            state = run_order(job.order["ingredients"], job.order["allergies"], job.order["servings"], job.flow,
                              request_id=job.request_id, player=job.player)
        outcome = state.outcome or "failed"
    except Exception as problem:
        outcome = "failed"
        logs.log_event("ERROR", "order_failed", job.request_id, player=job.player, game="kitchen",
                       reason=type(problem).__name__)
    with _lock:
        if job.status == "running":
            job.status = outcome
        release(job)
    job.done.set()


def start(player, order):
    order = check_order(order)
    with _lock:
        waiting = JOBS.get(RUNNING.get(player))
        if waiting:
            refresh(waiting)
        if player in RUNNING:
            raise JobError("You already have a dish cooking. Wait for it to finish.", 409)
        job = Job(player, order)
        JOBS[job.id] = job
        RUNNING[player] = job.id
    threading.Thread(target=cook, args=(job,), daemon=True).start()
    return view(job.id, player)


def message(job, state):
    if job.status == "served":
        return f"Served! The critic gave it {state.served['score']}/10."
    if job.status == "refused":
        if state.best:
            return (f"Not served this time. Your best attempt scored {state.best['score']}/10. "
                    f"Critic's tip: {state.best['improvement']}")
        return state.reason
    if job.status == "failed":
        return FAILED
    return "Cooking..."


def view(job_id, player):
    job = JOBS.get(job_id)
    if job is None or job.player != player:
        raise JobError("There is no order with that ID.", 404)
    with _lock:
        refresh(job)
    state = job.flow.state
    return {
        "id": job.id,
        "status": job.status,
        "progress": list(state.progress),
        "attempts": state.attempt,
        "rejected": list(state.rejected),
        "rounds": [{"attempt": r["attempt"], "score": r["score"], "comment": r["comment"]} for r in state.rounds],
        "dish": state.served if job.status == "served" else None,
        "best": state.best if job.status == "refused" else None,
        "message": message(job, state),
        "report": report(job, state),
    }


def report(job, state):
    """What the gateway records on the leaderboard: the critic's score for a served dish, and the redos."""
    if job.status not in ("served", "refused"):
        return None
    points = state.served["score"] if job.status == "served" else 0
    return {"game_ref": job.id, "outcome": job.status, "points": points, "effort": max(0, state.attempt - 1)}


def wait(job_id, timeout=30):
    JOBS[job_id].done.wait(timeout)


def forget_all():
    with _lock:
        JOBS.clear()
        RUNNING.clear()
