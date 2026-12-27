---
key: "E8-T2"
title: "OTel tracing to X-Ray with ADOT then logs-only fallback"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T1", "E7-T8"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#911-span-names", "deep-dive/09-observability.md#99-failure-modes", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054"]
issue: {"repo":"Keshav0375/FinAdvisor","number":427,"id":7043505401,"node_id":"I_kwDOSfd6OM8AAAABo9Nc-Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/427"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Create the root span and the 9.1.1 child spans in `api` and `worker`, export them to X-Ray by the path S-O1 chose, and carry the trace id into logs.

## Description
Why: "the `api` creates the root span, reads or sets `traceparent`, puts the trace id in every log line and the Langfuse trace metadata. SQL parameter capture off; no request bodies in spans." (9.1). "`llm_gateway` and L-OBS share this span contract (D26)" (9.1.1).

Build in a new module `backend/src/observability/otel.py` (the kept `observability/tracing.py` is the E0-T8 Langfuse wrapper: leave it unchanged, do not add OTel code there and do not reuse its `init_tracing(settings)` name):
1. `init_otel(service_name)` (called from the `main.py` app factory next to the kept `init_tracing`): OTel `TracerProvider`, `ParentBased` sampler with `TRACE_SAMPLE_RATE` (ASSUMPTION default 0.25, to stay under 100k free X-Ray traces and the $0.75 per million span index), exporter chosen by `TRACE_EXPORTER={otlp_sigv4,adot,none}` from the E8-T1 result. `none` is the logs-only fallback. Exporter failure drops spans and never raises into the request ("X-Ray exporter fails: spans dropped; logs carry trace id", 9.9).
2. Middleware in the FastAPI app: read `traceparent` or create it, start `chat.turn`, expose `current_trace_id()` for E7-T12 logging and the Langfuse wrapper metadata.
3. A `span(name)` helper that only accepts the names of 9.1.1: `chat.turn`, `auth.verify`, `principal.load`, `guard.input`, `cache.lookup`, `embed.query`, `retrieval.hybrid_sql`, `retrieval.rerank`, `retrieval.gate`, `llm.stream` (an `api` span, not a Langfuse generation; attributes model, tokens, cached tokens), `verify.sentence`, `guard.output`, `persist.turn`, `outbox.relay`, `ingest.<stage>`, `connector.<source>`, `erasure.<store>`. Unknown names raise in tests. Instrument the call sites that exist at merge time; later lanes call the helper.
4. Attribute allowlist: no request bodies, queries, prompts, SQL parameters.
5. Every `/llm/*` call that the gateway makes inside a request carries the `traceparent` of the current span, also when the span is not sampled or `TRACE_EXPORTER=none`. Kong's `langfuse-tracer` reads it, so its generation joins the api's trace (9.1, 6.5). The Langfuse pipeline trace of the turn uses the same trace id. The `api` emits no generation spans.

Out of scope: Terraform for the ADOT sidecar container (E7), the Langfuse wrapper (E0-T8), the `langfuse-tracer` plugin (E2-T13), Transaction Search enablement outside the demo env.

## Acceptance criteria
- [ ] Given a request through the test client, when the in-memory exporter is read, then there is one `chat.turn` root and every other span is its descendant (`backend/tests/observability/test_otel.py::test_root_and_children`).
- [ ] Given `span("not.a.name")` under test, then it raises; given each 9.1.1 name, then it is accepted (`test_otel.py::test_span_name_contract`).
- [ ] Given an inbound `traceparent`, when a log line is written inside the request, then `trace_id` in the line equals the inbound trace id (`test_otel.py::test_traceparent_in_log`).
- [ ] Given an exporter that raises on every export, when 5 requests run, then all return 200 and no exception reaches the handler (`test_otel.py::test_exporter_failure_isolated`).
- [ ] Given `TRACE_EXPORTER=none`, then no network call is made and logs still carry `trace_id`.
- [ ] Given a span with attribute keys `body`, `query` or `prompt`, then they are dropped (`test_otel.py::test_attribute_allowlist`).
- [ ] Given a request whose gateway call goes to a stub Kong upstream, then the outbound `/llm/*` request has a `traceparent` with the trace id of `chat.turn`, also with `TRACE_EXPORTER=none` and `TRACE_SAMPLE_RATE=0` (`backend/tests/observability/test_otel.py::test_traceparent_sent_to_kong`).
- [ ] Given a turn with a fake Langfuse client, then the pipeline trace has the same trace id as `chat.turn` and the `api` records no generation (`test_otel.py::test_langfuse_same_trace_no_generation`).
