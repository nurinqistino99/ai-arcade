import guard
from arcade import adk_model, model_label

GAME = "quiz"


def role_for(name):
    return f"quiz_{name}"


def get_model(name):
    return adk_model(GAME, role_for(name), timeout=guard.MODEL_TIMEOUT_SECONDS)


def name_for(name):
    """The model behind an agent, for the server-side trace and cost report only. Never sent to the page."""
    return model_label(role_for(name))
