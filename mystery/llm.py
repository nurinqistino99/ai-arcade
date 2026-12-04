import guard
from arcade import langchain_model, model_label

GAME = "mystery"
MODEL_TIMEOUT_SECONDS = guard.MODEL_TIMEOUT_SECONDS
_models = {}


def role_for(step):
    return {"interrogate": "mystery_suspect", "search_room": "mystery_narrator",
            "consult_files": "mystery_files"}.get(step)


def get_llm(role=None):
    if role not in _models:
        _models[role] = langchain_model(GAME, role, MODEL_TIMEOUT_SECONDS)
    return _models[role]


def name_for(role=None):
    return model_label(role)
