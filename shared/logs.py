"""Structured logs (handout Stage 11, brief 9.3): one JSON object per line, from every service.

Every line has the time, the service, the level, the event and the request ID. The request ID is made by the
gateway for each click and sent to the game in the X-Request-ID header, so one click can be followed everywhere.
Never written down: passwords, tokens, keys, cookies, emails, full prompts (NEVER_LOG), and secrets inside values.
Full prompts and replies go to the trace tool instead (shared/tracing.py).
"""
import contextvars
import json
import logging
import logging.handlers
import os
import re
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the repository
SERVICE_NAME = os.environ.get("SERVICE_NAME", "arcade")  # each service sets its own name, see service_name()
# A field whose name holds one of these words is never written: its value becomes "[hidden]".
# Matched as whole words, so "access_token" is hidden but "input_tokens" (a count) is kept.
NEVER_LOG = {"password", "token", "api_key", "secret", "authorization", "cookie",
             "email", "prompt", "key", "hash", "killer", "solution", "correct"}
MAX_FIELD_LENGTH = 300
HIDDEN = "[hidden]"
CUT = "...[cut]"
# Secrets that can hide inside an ordinary value: a model key, a sign-in token (JWT), an email address.
SECRET_VALUES = re.compile(r"sk-[A-Za-z0-9_-]{8,}|eyJ[\w-]+\.[\w-]+\.[\w-]*|[\w.+-]+@[\w-]+\.[\w.-]+|\$argon2\S*")
REQUEST_ID = re.compile(r"req_[0-9a-f]{12}")
LEVELS = {"DEBUG": logging.DEBUG, "INFO": logging.INFO, "WARNING": logging.WARNING, "ERROR": logging.ERROR}

LOGGER = logging.getLogger("arcade.events")
LOGGER.setLevel(logging.INFO)
LOGGER.propagate = False

_request_id = contextvars.ContextVar("request_id", default=None)
_player = contextvars.ContextVar("player", default=None)


def service_name(default):
    """The service's name: SERVICE_NAME from the settings if set, otherwise the name the service gives."""
    return os.environ.get("SERVICE_NAME", "").strip() or default


def new_request_id():
    return "req_" + uuid.uuid4().hex[:12]


def valid_request_id(value):
    """Only a request ID made by the gateway is reused; anything else could forge lines in the log."""
    return bool(value) and bool(REQUEST_ID.fullmatch(value))


@contextmanager
def request_context(request_id, player=None):
    """Inside this block every log line belongs to this click (and this player), unless it says otherwise."""
    tokens = (_request_id.set(request_id), _player.set(player))
    try:
        yield
    finally:
        _player.reset(tokens[1])
        _request_id.reset(tokens[0])


def current_request_id():
    return _request_id.get()


def current_player():
    return _player.get()


# --- cleaning ---

def secret_name(name):
    words = "_" + re.sub(r"[^a-z0-9]+", "_", str(name).lower()) + "_"
    return any(f"_{word}_" in words for word in NEVER_LOG)


def clean_value(value):
    if isinstance(value, dict):
        return clean_fields(value)
    if isinstance(value, (list, tuple, set)):
        return [clean_value(item) for item in value]
    if isinstance(value, str):
        value = SECRET_VALUES.sub(HIDDEN, value)
        return value if len(value) <= MAX_FIELD_LENGTH else value[:MAX_FIELD_LENGTH] + CUT
    return value


def clean_fields(fields):
    """Hide every field named in NEVER_LOG, hide secrets inside values, and cut long values."""
    return {name: HIDDEN if secret_name(name) else clean_value(value) for name, value in fields.items()}


# --- writing ---

class StandardOutput(logging.Handler):
    """Writes each line to the current standard output (the container's log), one line per event."""
    def emit(self, record):
        sys.stdout.write(self.format(record) + "\n")
        sys.stdout.flush()


def reset_handlers():
    """Set up where lines go: standard output always, and a file that rotates every night if LOG_DIR is set."""
    for handler in list(LOGGER.handlers):
        LOGGER.removeHandler(handler)
        handler.close()
    LOGGER.setLevel(LEVELS.get(os.environ.get("LOG_LEVEL", "").strip().upper(), logging.INFO))
    LOGGER.addHandler(StandardOutput())
    folder = os.environ.get("LOG_DIR", "").strip()
    if folder:
        folder = ROOT / folder  # a relative folder is inside the repository, so all four services share it
        folder.mkdir(parents=True, exist_ok=True)
        keep = int(os.environ.get("LOG_KEEP_DAYS", "").strip() or 7)
        LOGGER.addHandler(logging.handlers.TimedRotatingFileHandler(
            Path(folder) / f"{SERVICE_NAME}.log", when="midnight", backupCount=keep, encoding="utf-8", utc=True))


def log_event(level, event, request_id, **fields):
    """Write one JSON line: time, service, level, event, request ID, player, and the cleaned fields."""
    if not LOGGER.handlers:
        reset_handlers()
    level = level.upper()
    player = fields.pop("player", None) or current_player()
    line = {"time": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "service": SERVICE_NAME, "level": level, "event": event,
            "request_id": request_id or current_request_id(), "player": player, **clean_fields(fields)}
    LOGGER.log(LEVELS.get(level, logging.INFO), json.dumps(line, ensure_ascii=False, default=str))
    return line


PLAYER_ID = re.compile(r"[A-Za-z0-9-]{1,24}")


def note(request, **fields):
    """Add fields (a refusal's reason, the player) to this request's log line."""
    if not hasattr(request.state, "log"):
        request.state.log = {}
    request.state.log.update(fields)


def watch(app, name, from_gateway=False):
    """One log line for every request a service answers, and the request ID on every answer.
    The gateway (from_gateway=False) always makes a new request ID. A game (from_gateway=True) reuses the one
    the gateway sent, so one click has one ID in every service."""
    global SERVICE_NAME
    SERVICE_NAME = service_name(name)
    reset_handlers()

    @app.middleware("http")
    async def request_log(request, call_next):
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if from_gateway and valid_request_id(incoming) else new_request_id()
        player = request.headers.get("x-player-id", "") if from_gateway else ""
        player = player if PLAYER_ID.fullmatch(player) else None
        started = time.perf_counter()
        with request_context(request_id, player):
            try:
                response = await call_next(request)
            except Exception:
                log_event("ERROR", "request_failed", request_id, method=request.method, path=request.url.path,
                          status=500, latency_ms=round((time.perf_counter() - started) * 1000), outcome="error")
                raise
            status = response.status_code
            outcome, level, event = (("ok", "INFO", "request") if status < 400 else
                                     ("rejected", "WARNING", "request_refused") if status < 500 else
                                     ("error", "ERROR", "request_failed"))
            extra = dict(getattr(request.state, "log", {}))
            log_event(level, event, request_id, player=extra.pop("player", None) or player,
                      method=request.method, path=request.url.path, status=status,
                      latency_ms=round((time.perf_counter() - started) * 1000), outcome=outcome, **extra)
        response.headers["X-Request-ID"] = request_id
        return response


def timed_model_call(game, step, request_id, call, model="unknown"):
    """Time one model call and record it (shared/recorder.py), which also writes its model_call line, so the cost
    report and the logs always agree. `call` returns {"value", "input_tokens", "output_tokens"}."""
    from recorder import record
    started = time.time()
    try:
        answer = call()
    except Exception:
        record(game, step, started, 0, 0, model, outcome="error", request_id=request_id)
        raise
    record(game, step, started, answer.get("input_tokens", 0), answer.get("output_tokens", 0), model,
           request_id=request_id)
    return answer["value"]
