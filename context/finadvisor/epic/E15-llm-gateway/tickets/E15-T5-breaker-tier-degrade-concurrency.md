---
key: "E15-T5"
title: "Circuit breaker, tier degrade to Haiku then retrieval-only, concurrency slot"
epic: "E15"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E15-T2"]
arch_refs: ["deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/12-ai-system.md#1210-config-keys-names-proposed-values-from-the-decision", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":376,"id":7043456444,"node_id":"I_kwDOSfd6OM8AAAABo9KdvA","url":"https://github.com/Keshav0375/FinAdvisor/issues/376"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Add the breaker, the Sonnet 5.5 to Haiku 5.5 to retrieval-only degrade ladder, the in-flight concurrency slot with a short queue, and header-driven rate throttling to the gateway.

## Description
Why (12.3, 12.2 stage 9): "Circuit breaker: opens after 5 failures in 30 s for 30 s"; Sonnet 529/5xx/breaker open gives Haiku 5.5 with the same prompt and an SSE `degraded` event; last tier is retrieval-only passages at $0 LLM; "concurrency slot (max 8 in flight, 2 s queue)", queue full gives 429 `BUSY`; "the gateway throttles from `anthropic-ratelimit-*` response headers".

Build in `backend/src/llm_gateway/` (`breaker.py`, `limits.py`, update `gateway.py`):
1. Breaker keyed per model: opens after `BREAKER_FAILS=5` failures within `BREAKER_WINDOW_S=30`, stays open 30 s, then half-opens with one probe. Failures counted: 429 (after the T2 retry), 529, 5xx, connect errors; not 4xx client errors.
2. Degrade: when the T2 retry is exhausted or the Sonnet breaker is open, re-issue the same `GatewayRequest` with `model=DEGRADE_MODEL` before any token is sent, and emit `degraded` (reason `answer_model_unavailable`) first. If Haiku also fails or its breaker is open, emit `degraded` reason `retrieval_only` and end with `done`; the workflow (T4) then renders the passages. If S-C1 says Haiku lacks citations, the Haiku answer carries no `citation` events and the stream ends with a `done` field `citations: none` so the verifier marks `verification: partial` (12.3). No degrade after the first token (12.4).
3. Concurrency: `asyncio.Semaphore(LLM_MAX_INFLIGHT=8)`, wait up to `LLM_QUEUE_WAIT_MS=2000`, then raise `Busy` (the API maps it to 429 `BUSY`, T4 owns the mapping; add it here if T4 has not landed).
4. Rate throttle: after each response read `anthropic-ratelimit-requests-remaining` and `-reset`; when remaining is 0, hold new calls until reset (cap 1.5 s, else treat as 429 path).

Config keys: `LLM_MAX_INFLIGHT`, `LLM_QUEUE_WAIT_MS`, `BREAKER_FAILS`, `BREAKER_WINDOW_S`.

Out of scope: month-to-date hard stop (T6), Bedrock (T7), user rate limit 6 req/min (Kong, E14).

## Acceptance criteria
- [ ] Given 5 failures within 30 s on a fake clock, when a 6th call arrives, then it is rejected without a network call; after 30 s one probe is let through and success closes the breaker (`backend/tests/llm_gateway/test_breaker.py::test_opens_after_5_in_30s`, `::test_half_open_probe`).
- [ ] Given Sonnet cassettes 529 twice then a Haiku 200 cassette, when streamed, then events are `degraded`, `delta`+, `done` and the second request used `claude-haiku-5-5` (`test_degrade.py::test_sonnet_to_haiku`).
- [ ] Given both models failing, then the stream is `degraded retrieval_only` then `done` with no LLM text (`test_degrade.py::test_retrieval_only_last_tier`).
- [ ] Given a failure after the first delta, then no degrade occurs and `error UPSTREAM_INTERRUPTED` is emitted (`test_degrade.py::test_no_degrade_mid_stream`).
- [ ] Given 8 streams in flight and a 9th waiting, then the 9th raises `Busy` after 2 s (fake clock) and succeeds if a slot frees before (`test_limits.py::test_queue_full_busy`, `::test_slot_freed_in_time`).
- [ ] Given a response with `anthropic-ratelimit-requests-remaining: 0` and reset in 1 s, then the next call waits and does not hit the network before then (`test_limits.py::test_header_throttle`).
