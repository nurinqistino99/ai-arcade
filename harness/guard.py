"""The AI harness: the checks around every model call, shared by all three games.

The model only writes words. This module cleans what the player types, checks what the model sends back,
and keeps every game inside its limits. The games' own code still makes every decision.
"""
import json
import re

from pydantic import BaseModel, ValidationError

MAX_INPUT = 200
MIN_INPUT = 2
CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
MAX_STEPS = 12
MAX_TOKENS_PER_GAME = 20000
MODEL_TIMEOUT_SECONDS = 30
# What a game uses when a model answer is unreadable even after one more try.
# mystery: the suspect's answer is "unclear" (and the question is not counted).
# kitchen and quiz: None means "give up this step": the order fails or the round does not start.
SAFE_FALLBACKS = {"mystery": "unclear", "kitchen": None, "quiz": None}


class BadInput(ValueError):
    """The player's text is empty or too short after cleaning. The message is safe to show."""


def clean_input(text, limit=MAX_INPUT):
    """Remove control characters, collapse spaces, trim, cut to the limit. The result is data, never an order."""
    text = CONTROL_CHARACTERS.sub(" ", str(text or ""))
    text = " ".join(text.split())[:limit].strip()
    if len(text) < MIN_INPUT:
        raise BadInput("Please type a little more.")
    return text


def _json_in(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the answer")
    return json.loads(text[start:end + 1])


def validate(reply, shape, game):
    """Check one model answer against its shape. Never raises: an unreadable answer gives the game's fallback.

    shape is a Pydantic model (answers with fields) or str (answers that must be plain text only).
    """
    fallback = SAFE_FALLBACKS[game]
    if shape is str:
        if not isinstance(reply, str):
            return fallback
        return reply.strip() or fallback
    try:
        if isinstance(reply, shape):
            return reply
        if isinstance(reply, BaseModel):
            reply = reply.model_dump()
        if isinstance(reply, str):
            reply = _json_in(reply)
        if not isinstance(reply, dict):
            return fallback
        return shape.model_validate(reply)
    except (ValidationError, ValueError, TypeError):
        return fallback


def within_budget(steps, tokens):
    """True while both counters are under their caps. Games call it before every model call."""
    return steps < MAX_STEPS and tokens < MAX_TOKENS_PER_GAME


def never_in(prompt, secrets):
    """Test helper: fail if any secret appears in a prompt (or a list of prompts), whatever its case."""
    prompts = [prompt] if isinstance(prompt, str) else list(prompt)
    seen = "\n".join(str(text) for text in prompts).lower()
    for secret in secrets:
        if secret and str(secret).lower() in seen:
            raise AssertionError(f"a secret reached the model: {secret!r}")
