"""Stage 11: traces. Full prompts and replies go to the trace tool (never to the logs), tagged with the request ID."""
import json

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import games
import logs
import tracing
from conftest import OWNER


def test_tracing_is_off_without_a_collector(monkeypatch):
    monkeypatch.setattr(tracing, "tracer", None)
    monkeypatch.setenv("PHOENIX_COLLECTOR_ENDPOINT", "")
    assert tracing.enable("mystery").startswith("off")
    with tracing.trace("mystery.move") as span:
        assert span is None


def test_a_move_is_one_trace_with_the_prompt_and_the_request_id(game, monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(tracing, "tracer", None)
    assert tracing.enable("mystery", provider=provider).startswith("on")
    try:
        with logs.request_context("req_dddddddddddd", OWNER):
            games.act(game, OWNER, {"action": "ask", "suspect": "s1", "question": "Where were you?"})
    finally:
        tracing.disable()
    spans = exporter.get_finished_spans()
    move = next(s for s in spans if s.name == "mystery.move")
    assert move.attributes["request_id"] == "req_dddddddddddd" and move.attributes["user.id"] == OWNER
    assert move.attributes["session.id"] == game
    everything = json.dumps([dict(s.attributes) for s in spans])
    assert "You are Victor Hale" in everything, "the full prompt is in the trace"
    assert {s.context.trace_id for s in spans} == {move.context.trace_id}, "one click, one trace"
