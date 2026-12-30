---
name: test-ai
description: How to test FinAdvisor model behaviour with cassettes, stubs and eval gates without paid calls.
---

# Testing model behaviour

Rules under test: `sde:code-ai`. How to run pytest: `sde:test-unit`, `sde:test-integration`.

## No live calls

Tests and PR CI call no paid service
(`context/finadvisor/arch/deep-dive/14-delivery-workflows.md#141-principles`, D17). Use:

| Need | Tool |
|---|---|
| provider HTTP | `replay("<cassette>")`, files in `backend/tests/fixtures/cassettes/` |
| streaming through Kong | `tests/kong/stub_openai.py` (built by E2-T5) with the Kong container |
| exported spans | `OtlpSink` in `backend/tests/helpers/otlp_sink.py` |
| whole answer flow | `eval run --suite smoke --target local --llm-mode replay` in `backend/` (built by E5-T1): 40 fixtures, 0 live calls, at most 5 minutes |

- Recording needs `REPLAY_RECORD=1` and a real key, locally only; it is refused in CI. Without a
  key, write the cassette by hand from the provider's documented shape, say so in the report and
  mark live behaviour UNVERIFIED (source: `docs/testing.md`, `context/finadvisor/epic/plan.md`
  section 1).
- Never record personal data or credentials. A prompt change needs refreshed cassettes.
- `python -c` or a test that reaches `api.openai.com` is a failure of the ticket.

## Cases to cover
(source: `context/finadvisor/arch/deep-dive/12-ai-system.md#1213-done-checks`)

- invented source label, quote not in the chunk, number not in the quote: sentence not emitted;
- output that breaks the schema, or is cut off: no unverified text released;
- `sufficient=false`, gate refusal, no rerank score with and without the floor;
- 429, 5xx before the first token, drop after the first token: the exact retry, degrade, error
  code and ledger rows;
- a 429 does not open the breaker; each shed level starts and recovers;
- cache key changes with each of its fields; a hit re-verifies under RLS;
- SSE order and consecutive `seq`; no DB connection held during the stream;
- the eight events only, with no text in `status`.

## Eval gates

- Release thresholds: citation accuracy >= 0.95, faithfulness >= 0.90, leaks = 0, recall@k drop
  <= 2 points; a judge counts only with TPR and TNR >= 0.8
  (`context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md#136-release-gate`).
- Never lower a threshold to pass. An underpowered comparison is "inconclusive" and the component
  stays off.
- Gate thresholds: `python scripts/fit_gate.py --check` and `scripts/check_gate_committed.py` in
  `backend/` prove the committed file matches its set and reranker, not answer quality. The
  committed set is a synthetic demo until E5-T3.
- Stats code is checked against the arch numbers
  (`context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md#1310-done-checks`).
- A leak probe uses another firm's honeytoken and must find 0.

## Not proven by these tests

Latency (TTFT p50 < 2.0 s, p95 < 3.5 s), real quote accuracy and provider pass-through need a
live run (`context/finadvisor/arch/deep-dive/02-quality-attributes.md#21-latency`). Report them
as UNVERIFIED with the ticket that measures them (E2-T2, E5-T10, E9-T1).
