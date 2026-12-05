"""Stage 11: traces of an order: every crew step carries the order's request ID, even on CrewAI's threads."""
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import tracing
from flow import run_order


def test_each_crew_step_is_a_span_with_the_orders_request_id(monkeypatch):
    # conftest.py switches OpenTelemetry off for the other kitchen tests; this test needs it on.
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(tracing, "tracer", None)
    assert tracing.enable("kitchen", provider=provider).startswith("on")
    try:
        run_order(["rice", "egg"], [], 2, request_id="req_eeeeeeeeeeee", player="AR-ONE")
    finally:
        tracing.disable()
    spans = exporter.get_finished_spans()
    steps = [s for s in spans if s.name.startswith("kitchen.")]
    assert {s.name for s in steps} >= {"kitchen.inspect_pantry", "kitchen.cook", "kitchen.judge", "kitchen.nutrition"}
    assert {s.attributes["request_id"] for s in steps} == {"req_eeeeeeeeeeee"}
    assert {s.attributes["session.id"] for s in steps} == {"req_eeeeeeeeeeee"}
    assert any(s.name.endswith(".kickoff") for s in spans), "CrewAI's own spans (with the task text) are there too"
