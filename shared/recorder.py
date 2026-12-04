import time

CALLS = []


def record(game, step, started, input_tokens, output_tokens, model, outcome="ok", retries=0):
    CALLS.append({
        "game": game, "step": step, "started": started, "seconds": time.time() - started,
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "model": model, "outcome": outcome, "retries": retries,
    })
