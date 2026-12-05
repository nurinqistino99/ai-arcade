"""Stage 11: traces of a quiz round: the writer and the whole panel are in one trace with the request ID."""
import json

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import engine
import logs
import tracing


def test_a_round_is_one_trace_with_the_request_id(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(tracing, "tracer", None)
    assert tracing.enable("quiz", provider=provider).startswith("on")
    try:
        match = engine.new_game("AR-PLAYER01", "Space")
        with logs.request_context("req_ffffffffffff", "AR-PLAYER01"):
            match.next_round()
    finally:
        tracing.disable()
    spans = exporter.get_finished_spans()
    round_span = next(s for s in spans if s.name == "quiz.round")
    assert round_span.attributes["request_id"] == "req_ffffffffffff" and round_span.attributes["session.id"] == match.id
    inside = [s for s in spans if s.context.trace_id == round_span.context.trace_id]
    assert len(inside) > 6, "the writer and the five panel agents are inside the round's trace"
    assert "Zippy Lee" in json.dumps([dict(s.attributes) for s in inside]), "the full prompts are in the trace"
