"""Traces (handout Stage 11, brief 9.3): full prompts and replies go to a trace tool, never to the logs.

The trace tool is Arize Phoenix, run on this computer only (docker compose --profile traces), with sign-in on and
traces deleted after 7 days. Tracing is off unless PHOENIX_COLLECTOR_ENDPOINT is set in .env, so tests and the
practice run never send anything.

Idea from CrewAI_SupportDesk/tracing.py and google_SupportDesk/tracing.py: enable() once when the service starts,
then trace(name) around one game step. Rewritten here for Phoenix (OpenTelemetry), one instrumentor per framework.
"""
import contextlib
import importlib
import os

import logs

INSTRUMENTORS = {
    "mystery": ("openinference.instrumentation.langchain", "LangChainInstrumentor"),
    "kitchen": ("openinference.instrumentation.crewai", "CrewAIInstrumentor"),
    "quiz": ("openinference.instrumentation.google_adk", "GoogleADKInstrumentor"),
}
OFF = "off: no PHOENIX_COLLECTOR_ENDPOINT in .env"

tracer = None
instrumentor = None
status = OFF


def enable(game, provider=None):
    """Start sending this game's model calls to Phoenix. `provider` is only for tests (spans kept in memory)."""
    global tracer, instrumentor, status
    if tracer is not None:
        return status
    endpoint = os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "").strip()
    if provider is None and not endpoint:
        status = OFF
        return status
    module, name = INSTRUMENTORS[game]
    try:
        instrumentor_class = getattr(importlib.import_module(module), name)
        if provider is None:
            from phoenix.otel import register
            # PHOENIX_API_KEY in .env is sent as the authorization header by register() itself.
            provider = register(endpoint=endpoint, project_name=f"ai-arcade-{game}", batch=True,
                                set_global_tracer_provider=False, verbose=False)
    except ImportError:
        status = f"off: install arize-phoenix-otel and {module.replace('.', '-')}"
        return status
    instrumentor = instrumentor_class()
    instrumentor.instrument(tracer_provider=provider, skip_dep_check=True)
    tracer = provider.get_tracer("ai-arcade")
    status = f"on: sending traces to {endpoint or 'a test collector'}"
    logs.log_event("INFO", "tracing", None, game=game, status=status)
    return status


def disable():
    global tracer, instrumentor, status
    if instrumentor is not None:
        instrumentor.uninstrument()
    tracer, instrumentor, status = None, None, OFF


@contextlib.contextmanager
def trace(name, session_id=None, request_id=None, player=None):
    """One span around one game step. Every model call inside it becomes a child span with the full prompt.
    The request ID links the trace to the log lines; session.id groups all moves of one game in Phoenix."""
    if tracer is None:
        yield None
        return
    from openinference.instrumentation import using_attributes
    request_id = request_id or logs.current_request_id() or ""
    player = player or logs.current_player() or ""
    with using_attributes(session_id=session_id or "", user_id=player, metadata={"request_id": request_id}):
        with tracer.start_as_current_span(name) as span:
            span.set_attribute("request_id", request_id)
            span.set_attribute("user.id", player)
            span.set_attribute("session.id", session_id or "")
            yield span
