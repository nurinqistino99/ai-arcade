import os

from dotenv import load_dotenv

load_dotenv()

DEFAULTS = {"LLM_PROVIDER": "fake", "LLM_MODEL": "fake", "LLM_API_KEY": "", "LLM_BASE_URL": ""}


def setting(name, default=None):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    if default is None:
        raise RuntimeError(f"{name} is not set. Add it to .env")
    return default


def llm_settings():
    return {name: setting(name, default) for name, default in DEFAULTS.items()}


def is_fake():
    return llm_settings()["LLM_PROVIDER"].lower() == "fake"
