---
key: "E8-T2"
title: "OTel tracing to X-Ray with ADOT then logs-only fallback"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T1", "E2-T15", "E7-T11"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#911-span-names", "deep-dive/09-observability.md#99-failure-modes", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054"]
issue: {"repo":"Keshav0375/FinAdvisor","number":427,"id":7043505401,"node_id":"I_kwDOSfd6OM8AAAABo9Nc-Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/427"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the root span and the 9.1.1 child spans in `api` and `worker`, export them to X-Ray by the path S-O1 chose, and carry the trace id into logs.

## Description
Why: "It drops any inbound `traceparent`, creates the root span, sets `traceparent`, puts the trace id in every log line and the Langfuse trace metadata." "SQL parameter capture off; no request bodies in spans." (9.1). "`llm_gateway` and L-OBS share this span contract (D26)" (9.1.1).

Build in a new module `backend/src/observability/otel.py` (the kept `observability/tracing.py` is the E0-T8 Langfuse wrapper: leave it unchanged, do not add OTel code there and do not reuse its `init_tracing(settings)` name):
1. `init_otel(service_name)` (called from the `main.py` app factory next to the kept `init_tracing`, and at `worker` start): OTel `TracerProvider`, `ParentBased` sampler with `TRACE_SAMPLE_RATE` (ASSUMPTION default 0.25, to stay under 100k free X-Ray traces and the $0.75 per million span index), exporter chosen by `TRACE_EXPORTER={otlp_sigv4,adot,none}` from the E8-T1 result. `none` is the logs-only fallback. Exporter failure drops spans and never raises into the request ("X-Ray exporter fails: spans dropped; logs carry trace id", 9.9).
2. Middleware in the FastAPI app: drop any inbound `traceparent`, start the root span `chat.turn` with a new trace id, set `traceparent` and bind it in the structlog context (the gateway of E2-T15 sends it from there), expose `current_trace_id()` for E7-T18 logging and the Langfuse wrapper metadata.
3. A `span(name)` helper that only accepts the names of 9.1.1: `chat.turn`, `auth.verify`, `principal.load`, `guard.input`, `cache.lookup`, `embed.query`, `retrieval.hybrid_sql`, `retrieval.rerank`, `retrieval.gate`, `llm.stream` (an `api` span, not a Langfuse generation; attributes model, tokens, cached tokens), `verify.sentence`, `guard.output`, `persist.turn`, `outbox.relay`, `ingest.<stage>`, `connector.<source>`, `erasure.<store>`. Unknown names raise in tests. Instrument the call sites that exist at merge time; later lanes call the helper.
4. Attribute allowlist: no request bodies, queries, prompts, SQL parameters.
5. Every `/llm/*` call that the gateway makes inside a request carries the `traceparent` of the current span, also when the span is not sampled or `TRACE_EXPORTER=none`. Kong's `langfuse-tracer` reads it, so its generation joins the api's trace (9.1, 6.5). The Langfuse pipeline trace of the turn uses the same trace id. The `api` emits no generation spans.

6. Only if E8-T1 chose the sidecar: add the ADOT collector container to the `api` and `worker` task definitions in `terraform/app/` (16.2: "ADOT in `terraform/app/`").

Out of scope: the Langfuse wrapper (E0-T8), the `langfuse-tracer` plugin (E2-T15), enabling Transaction Search (`bootstrap` stack).

Live run: E9-T3.

## Tests
- Unit: `backend/tests/observability/test_otel.py`
- Integration: `tests/compose/check_compose.sh` (case `trace_joins`)
- Plan / workflow: `tests/infra/test_adot.py`

## Acceptance criteria
- [ ] Given a request through the test client, when the in-memory exporter is read, then there is one `chat.turn` root and every other span is its descendant (`backend/tests/observability/test_otel.py::test_root_and_children`).
- [ ] Given `span("not.a.name")` under test, then it raises; given each 9.1.1 name, then it is accepted (`test_otel.py::test_span_name_contract`).
- [ ] Given a request with an inbound `traceparent`, when a log line is written inside the request, then `trace_id` in the line equals the trace id of `chat.turn` and differs from the inbound one (`test_otel.py::test_inbound_traceparent_dropped`).
- [ ] Given an exporter that raises on every export, when 5 requests run, then all return 200 and no exception reaches the handler (`test_otel.py::test_exporter_failure_isolated`).
- [ ] Given `TRACE_EXPORTER=none`, then no network call is made and logs still carry `trace_id` (`backend/tests/observability/test_otel.py::test_exporter_none`).
- [ ] Given a span with attribute keys `body`, `query` or `prompt`, then they are dropped (`test_otel.py::test_attribute_allowlist`).
- [ ] Given a request whose gateway call goes to a stub Kong upstream, then the outbound `/llm/*` request has a `traceparent` with the trace id of `chat.turn`, also with `TRACE_EXPORTER=none` and `TRACE_SAMPLE_RATE=0` (`backend/tests/observability/test_otel.py::test_traceparent_sent_to_kong`).
- [ ] Given E8-T1 chose the sidecar, when `terraform show -json` of the `app` plan is read, then the `api` and `worker` task definitions each have the ADOT container; given direct SigV4 or logs-only, neither has it (`tests/infra/test_adot.py::test_sidecar_follows_spike`).
- [ ] Given a turn with a fake Langfuse client, then the pipeline trace has the same trace id as `chat.turn` and the `api` records no generation (`test_otel.py::test_langfuse_same_trace_no_generation`).
- [ ] Given the compose Kong with a stub OpenAI and a stub Langfuse, when one `/llm/*` call is made with the api's `traceparent`, then the `langfuse-tracer` generation at the stub has the same trace id (`tests/compose/check_compose.sh`, case `trace_joins`).
