---
key: "E2-T8"
title: "Langfuse generation spans from the gateway, capture off on sensitive spans"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T2", "E0-T8"]
arch_refs: ["deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/12-ai-system.md#121-components-and-interfaces", "decision-logs.md#adr-051"]
issue: {"repo":"Keshav0375/FinAdvisor","number":378,"id":7043458344,"node_id":"I_kwDOSfd6OM8AAAABo9KlKA","url":"https://github.com/Keshav0375/FinAdvisor/issues/378"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Emit one Langfuse generation span per gateway call through the E0-T8 wrapper, with input and output capture off for sensitive spans and tracing never able to block or fail a request.

## Description
Why: 12.12 "Langfuse down or over unit cap: request unaffected (tracing never blocks)"; 9.3 sets a 50k units/month Hobby cap with a wrapper-side counter and sampler (E8-T5 owns the counter; this ticket only calls the wrapper). E0-T8 provides the SDK 5.3.0 wrapper with `mask_otel_spans` and capture-off.

Build `backend/src/llm_gateway/tracing.py` and call it from `gateway.py`:
- One generation per provider call: name `llm.answer` (or `llm.degrade`), model, `prompt_version`, `request_id`, `tenant_id`, usage (tokens in/out, cache read/write), cost from T3 (when T3 is merged, else omitted), `degraded` flag, stop reason, time to first token.
- The answer prompt carries retrieved firm text and the user question, so the answer span is a sensitive span: capture of input and output is off by default (metadata and usage only). A config flag `LANGFUSE_CAPTURE_SENSITIVE=false` is the only way to turn it on and is refused when the tenant `kind` is `firm` (ASSUMPTION: field arrives with E1-T2; until then the flag is refused outright in env).
- All tracing calls run fire-and-forget with a timeout of 100 ms budget on the request path; any exception or wrapper-disabled state is swallowed with a debug log `tracing_dropped`. When the wrapper reports the unit cap (`langfuse_cap`), the call becomes a no-op.

Out of scope: the unit counter and sampler (E8-T5), traces for other stages, prompt mirror (E5), OTel/X-Ray (E8).

From E1: `LANGFUSE_HOST` (`backend/src/config.py`) has no https or userinfo check.

## Acceptance criteria
- [ ] Given the T3 cited-answer cassette and a fake Langfuse client, when a stream completes, then exactly one generation is recorded with model, `prompt_version`, token usage and `request_id`, and its input and output fields are empty (`backend/tests/llm_gateway/test_tracing.py::test_one_generation_capture_off`).
- [ ] Given the fake client raises on every call, when a stream runs, then all answer events still arrive and the total added latency is < 100 ms (`test_tracing.py::test_tracing_failure_does_not_affect_request`).
- [ ] Given a 529-then-Haiku run, then two generations exist, the second named `llm.degrade` with `degraded=true` (`test_tracing.py::test_degrade_generation`).
- [ ] Given `LANGFUSE_CAPTURE_SENSITIVE=true` in an env config, then startup fails with a clear error (`test_tracing.py::test_capture_flag_refused`).
- [ ] Given the wrapper in the `langfuse_cap` state, then no client call is made (`test_tracing.py::test_cap_is_noop`).
