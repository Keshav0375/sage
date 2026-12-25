---
key: "E2-T5"
title: "Circuit breaker, terra to luna to retrieval-only, concurrency slot"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T2", "E2-T4"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use"]
issue: {"repo":"Keshav0375/FinAdvisor","number":376,"id":7043456444,"node_id":"I_kwDOSfd6OM8AAAABo9KdvA","url":"https://github.com/Keshav0375/FinAdvisor/issues/376"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Add the circuit breaker, the `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, the in-flight slot with a short queue, and header-driven throttling to `llm_gateway`.

## Description
Retry, breaker, degrade and concurrency live in `llm_gateway`; Kong retries are 0 on `/llm/*`. E2-T2 made `backend/src/llm_gateway/` with the one pre-first-token retry in `gateway.py`; E2-T3 the ledger in `transport.py`. All of this ticket applies to requests with role `answer` (ASSUMPTION: `local`, `offline`, `embeddings` and `aux` are not on the answer path).

**`breaker.py` (new).** One breaker per model, state in the gateway instance (one per process), clock injected.
- Opens after `BREAKER_FAILS=5` failures within `BREAKER_WINDOW_S=30`; stays open 30 s; then one probe call, success closes it, failure reopens it (the probe is an ASSUMPTION).
- A failure is each failed attempt: 429, 5xx, transport error, or a drop after the first token. Other 4xx and `MALFORMED_OUTPUT` do not count (ASSUMPTION).

**Degrade (`gateway.py`, change).** Only before the first content token.
1. Terra: the E2-T2 retry rule applies first. When it is exhausted (429, 5xx or a transport error), or terra's breaker is open, emit `degraded(reason="answer_model_unavailable")`, then send the same request with `role="degrade"`, `model=DEGRADE_MODEL` (route `/llm/degrade`, same prompt and schema, same retry rule).
2. Luna fails or its breaker is open: emit `degraded(reason="retrieval_only")`, then `done(stop_reason="retrieval_only")`, no model text. The reason strings are ASSUMPTION. E2-T4 renders the passages.
- A non-429 4xx does not degrade: `error` as today. After the first token: no retry, no degrade, `error UPSTREAM_INTERRUPTED`.

**Concurrency slot.** `asyncio.Semaphore(LLM_MAX_INFLIGHT=8)`, held for the whole stream including a degrade attempt, released on success, error and client disconnect. Wait at most `LLM_QUEUE_WAIT_MS=2000`, then raise `Busy` with `code="BUSY"`. The slot is taken after streaming has started, so the chat route sends `error BUSY` (arch's HTTP 429 applies only before streaming): E2-T4 builds it (`backend/src/chat_pipeline/pipeline.py`, `backend/src/api/chat.py`); add the mapping there if it is missing.

**Throttle from `x-ratelimit-*`.** UNCONFIRMED that Kong passes OpenAI's headers through. First read the `x-ratelimit-*` row in `docs/spikes/S-K1.md` (E2-T9).
- PASS: after each response read `x-ratelimit-remaining-requests` and `x-ratelimit-reset-requests` (formats like `120ms`, `1s`, `6m0s`; names are ASSUMPTION). When remaining is 0, hold the next call for that model until reset if that is <= 1.5 s, else treat it as a 429 (degrade). Absent headers change nothing.
- FAIL: build no throttle; 429 with `retry-after` is the only signal. Say so in the PR.
- Do not read Kong's own `rate-limiting` headers (`x-ratelimit-remaining-minute`): they are a different limit.

**Config (`backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`):** `LLM_MAX_INFLIGHT=8`, `LLM_QUEUE_WAIT_MS=2000`, `BREAKER_FAILS=5`, `BREAKER_WINDOW_S=30`, all with defaults and `> 0` checks.

The criteria that use `/v1/chat` build on E2-T4.

Tests use `httpx.MockTransport` and a fake clock (the replay recorder drops headers whose name contains `token`). No live call.

Out of scope: the $25 stop (E2-T6), the 6 requests/min user limit (Kong edge, E7-T15), Ollama as a fallback (never).

## Acceptance criteria
- [ ] After 5 failures within 30 s the next call for that model makes no request; after 30 s one probe goes through and success closes the breaker; 5 failures spread over more than 30 s do not open it (`backend/tests/llm_gateway/test_breaker.py::test_opens_after_5_in_30s`, `::test_half_open_probe`, `::test_window`).
- [ ] Terra 500, 500 then luna 200 gives `degraded`, `delta`+, `citation`+, `usage`, `done`, and the last request went to `/llm/degrade` with `gpt-6-luna`; with terra's breaker open only luna is called (`test_degrade.py::test_terra_to_luna`, `::test_open_breaker_skips_terra`).
- [ ] Both models failing gives `degraded` (`answer_model_unavailable`), `degraded` (`retrieval_only`), `done` and no `delta` (`test_degrade.py::test_retrieval_only`); a drop after the first delta gives `error UPSTREAM_INTERRUPTED` and no luna call (`::test_no_degrade_mid_stream`).
- [ ] With 8 streams held, a 9th raises `Busy` after 2 s and succeeds if one finishes first; a cancelled stream frees its slot (`test_concurrency.py::test_queue_full_busy`, `::test_slot_freed`, `::test_cancel_releases`).
- [ ] The chat route turns `Busy` into an SSE `error` with code `BUSY`, `retryable: true` (`backend/tests/chat_pipeline/test_busy.py::test_error_busy`).
- [ ] `x-ratelimit-remaining-requests: 0` with reset `1s` delays the next request until the clock passes 1 s; reset `6m0s` degrades without waiting; no headers means no delay (`test_throttle.py`; omit if the S-K1 row is FAIL).
- [ ] A transport error on terra and again on its retry gives `degraded (answer_model_unavailable)` and a `/llm/degrade` call (`backend/tests/llm_gateway/test_degrade.py::test_transport_error_degrades`).
