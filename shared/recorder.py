import os
import re
import time

import logs

CALLS = []
RUN = None  # report.py sets the run number it is playing (0 = warm-up); None in a normal game
MAX_KEPT = 10_000  # a game service runs for days: only the newest calls are kept in memory


def price(kind, model=None):
    """The price per million tokens from .env: the model's own price if set, otherwise the default, otherwise 0.
    One rule for the cost report (report.py) and the logs, so they always agree."""
    name = f"PRICE_{kind}_PER_M"
    if model:
        own = os.environ.get(f"{name}_{re.sub(r'[^A-Z0-9]', '_', str(model).upper())}", "").strip()
        if own:
            return float(own)
    return float(os.environ.get(name, "").strip() or 0)


def cost(call):
    return (call["input_tokens"] * price("INPUT", call["model"])
            + call["output_tokens"] * price("OUTPUT", call["model"])) / 1_000_000


def record(game, step, started, input_tokens, output_tokens, model, outcome="ok", retries=0,
           request_id=None, player=None):
    """Keep one model call for the cost report, and write it as one model_call log line."""
    ended = time.time()
    call = {
        "game": game, "run": RUN, "step": step, "started": started, "ended": ended, "seconds": ended - started,
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "model": model, "outcome": outcome, "retries": retries,
    }
    CALLS.append(call)
    if len(CALLS) > MAX_KEPT:
        del CALLS[: len(CALLS) - MAX_KEPT]
    level = "INFO" if outcome == "ok" else "ERROR" if outcome == "error" else "WARNING"
    logs.log_event(level, "model_call", request_id, player=player, game=game, step=step, model=model,
                   input_tokens=input_tokens, output_tokens=output_tokens, latency_ms=round(call["seconds"] * 1000),
                   cost_usd=round(cost(call), 8), outcome=outcome, retries=retries)
