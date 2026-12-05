import hmac
import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException


def load_settings(path=None):
    # The player build's launcher passes every setting itself (ARCADE_NO_DOTENV=1): no .env file is read there.
    if os.environ.get("ARCADE_NO_DOTENV") == "1":
        return
    # "utf-8-sig" also reads a file that a Windows editor saved with an invisible BOM mark at the start;
    # without it the first line's name would not match and that setting would be missed.
    load_dotenv(path, encoding="utf-8-sig")


load_settings()

DEFAULTS = {"LLM_PROVIDER": "fake", "LLM_MODEL": "fake", "LLM_API_KEY": "", "LLM_BASE_URL": ""}


def from_file(name):
    """Docker's way to pass a secret: NAME_FILE holds the path of a file with the value (docker-compose.yml)."""
    path = os.environ.get(f"{name}_FILE", "").strip()
    try:
        return open(path, encoding="utf-8").read().strip() if path else ""
    except OSError:
        return ""


def setting(name, default=None):
    value = os.environ.get(name, "").strip() or from_file(name)
    if value:
        return value
    if default is None:
        raise RuntimeError(f"{name} is not set. Add it to .env")
    return default


def llm_settings():
    return {name: setting(name, default) for name, default in DEFAULTS.items()}


ROLE_OVERRIDES = {"LLM_PROVIDER": "PROVIDER", "LLM_API_KEY": "API_KEY", "LLM_BASE_URL": "BASE_URL"}


def role_settings(role=None):
    settings = llm_settings()
    if role:
        for name, prefix in ROLE_OVERRIDES.items():
            settings[name] = setting(f"{prefix}_{role.upper()}", "") or settings[name]
    settings["LLM_MODEL"] = model_name(role)
    return settings


def is_fake(role=None):
    return role_settings(role)["LLM_PROVIDER"].lower() == "fake"


def model_name(role=None):
    if role:
        override = setting(f"MODEL_{role.upper()}", "")
        if override:
            return override
    return llm_settings()["LLM_MODEL"]


def model_label(role=None):
    """The model name the recorder writes for a call: "fake" when the free practice model answered, so the
    cost report never prices a practice call as a real one."""
    return "fake" if is_fake(role) else model_name(role)


def langchain_model(game, role=None, timeout=30):
    if is_fake(role):
        import itertools
        from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
        from langchain_core.messages import AIMessage
        from fake_model import fake_reply
        return GenericFakeChatModel(messages=itertools.cycle([AIMessage(content=fake_reply(game))]))
    from langchain.chat_models import init_chat_model
    s = role_settings(role)
    return init_chat_model(s["LLM_MODEL"], model_provider=s["LLM_PROVIDER"], api_key=s["LLM_API_KEY"] or None,
                           base_url=s["LLM_BASE_URL"] or None, timeout=timeout)


def crewai_llm(game, role=None, temperature=None, timeout=60):
    if is_fake(role):
        return practice_crewai_llm(game, role)
    from crewai import LLM
    s = role_settings(role)
    return LLM(model=s["LLM_MODEL"], provider=s["LLM_PROVIDER"], api_key=s["LLM_API_KEY"] or None,
               base_url=s["LLM_BASE_URL"] or None, temperature=temperature, timeout=timeout)


def practice_crewai_llm(game, role=None, answer=None, seen=None):
    from crewai import BaseLLM
    from fake_model import fake_reply
    reply = answer or (lambda prompt: fake_reply(game, role, prompt))

    class PracticeLLM(BaseLLM):
        def call(self, messages, *args, **kwargs):
            prompt = messages if isinstance(messages, str) else "\n".join(str(m.get("content", "")) for m in messages)
            if seen is not None:
                seen.append(prompt)
            return "Thought: I now know the final answer\nFinal Answer: " + reply(prompt)

        def supports_function_calling(self):
            return False

        def supports_stop_words(self):
            return False

        def get_context_window_size(self):
            return 8192

        def get_input_tokens_count(self, messages, tools=None, response_model=None):
            # A rough count (4 characters per token) without CrewAI's warning, which it prints on every call
            # for a model that cannot count its own tokens.
            text = messages if isinstance(messages, str) else " ".join(str(m.get("content", "")) for m in messages)
            return len(text) // 4 + 1

    return PracticeLLM(model="fake")


def adk_model(game, role=None, timeout=60):
    if is_fake(role):
        return practice_adk_model(game, role)
    from google.adk.models.lite_llm import LiteLlm
    s = role_settings(role)
    # drop_params: if a model cannot take a setting (a reasoning model and temperature, for example),
    # LiteLLM leaves that setting out instead of failing the call.
    extra = {"drop_params": True}
    effort = setting("LLM_REASONING_EFFORT", "")
    if effort:
        extra["reasoning_effort"] = effort  # "none" lets a reasoning model accept each agent's temperature
    return LiteLlm(model=f"{s['LLM_PROVIDER']}/{s['LLM_MODEL']}", api_key=s["LLM_API_KEY"] or None,
                   api_base=s["LLM_BASE_URL"] or None, timeout=timeout, **extra)


def practice_adk_model(game, role=None, answer=None, seen=None):
    from google.adk.models.base_llm import BaseLlm
    from google.adk.models.llm_response import LlmResponse
    from google.genai import types
    from fake_model import fake_reply
    reply = answer or (lambda prompt: fake_reply(game, role, prompt))

    class PracticeLlm(BaseLlm):
        async def generate_content_async(self, llm_request, stream=False):
            parts = [part.text for content in llm_request.contents for part in (content.parts or []) if part.text]
            instruction = llm_request.config.system_instruction if llm_request.config else ""
            prompt = "\n".join([str(instruction or ""), *parts])
            if seen is not None:
                seen.append(prompt)
            yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=reply(prompt))]))

    return PracticeLlm(model="fake")


def from_gateway(x_internal_secret: str = Header(default=""), x_player_id: str = Header(default="")):
    if not hmac.compare_digest(x_internal_secret.encode(), setting("INTERNAL_SECRET").encode()) or not x_player_id:
        raise HTTPException(403, "Only the gateway may call this.")
    return x_player_id
