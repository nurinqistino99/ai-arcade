import hmac
import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException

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


def model_name(role=None):
    if role:
        override = setting(f"MODEL_{role.upper()}", "")
        if override:
            return override
    return llm_settings()["LLM_MODEL"]


def langchain_model(game, role=None, timeout=30):
    if is_fake():
        import itertools
        from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
        from langchain_core.messages import AIMessage
        from fake_model import fake_reply
        return GenericFakeChatModel(messages=itertools.cycle([AIMessage(content=fake_reply(game))]))
    from langchain.chat_models import init_chat_model
    s = llm_settings()
    return init_chat_model(model_name(role), model_provider=s["LLM_PROVIDER"], api_key=s["LLM_API_KEY"] or None,
                           base_url=s["LLM_BASE_URL"] or None, timeout=timeout)


def from_gateway(x_internal_secret: str = Header(default=""), x_player_id: str = Header(default="")):
    if not hmac.compare_digest(x_internal_secret.encode(), setting("INTERNAL_SECRET").encode()) or not x_player_id:
        raise HTTPException(403, "Only the gateway may call this.")
    return x_player_id
