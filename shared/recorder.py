import time

CALLS = []
RUN = None  # report.py sets the run number it is playing (0 = warm-up); None in a normal game


def record(game, step, started, input_tokens, output_tokens, model, outcome="ok", retries=0):
    ended = time.time()
    CALLS.append({
        "game": game, "run": RUN, "step": step, "started": started, "ended": ended, "seconds": ended - started,
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "model": model, "outcome": outcome, "retries": retries,
    })
