---
key: "E1-T7"
title: "Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E1-T6"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9","deep-dive/12-ai-system.md#1210-config-keys-names-proposed-values-from-the-decision","decision-logs.md#adr-046"]
issue: {"repo":"Keshav0375/FinAdvisor","number":391,"id":7043470887,"node_id":"I_kwDOSfd6OM8AAAABo9LWJw","url":"https://github.com/Keshav0375/FinAdvisor/issues/391"}
branch: "feat/E1-T7-rerank-fallback"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/470"
updated: "2026-12-24"
---
## Summary
Reranks the 30 RRF candidates with Voyage `rerank-3-lite`, keeps 6, and falls back to RRF order on timeout or 429/5xx.

## Description
Quote 12.2 stage 7: "rerank-3-lite on 30 candidates, keep 6 ... timeout 700 ms or 429/5xx: keep RRF order, `retrieval_degraded`"; 12.12: "Voyage rerank down or slow | RRF order, `retrieval_degraded`".

Build: `VoyageClient.rerank(query, docs) -> list[(index, score)]` (extends the client of E1-T5, same retry-free-on-timeout rule: rerank is not retried), and `rerank_passages(query, passages: list[Passage]) -> RerankResult(passages[:6], degraded)` in `backend/src/retrieval/rerank.py`. Sets `Passage.rerank_score` (schema from E1-T6 already has the optional field; do not rename fields). `RERANK_TIMEOUT_MS=700`, `RERANK_TOP_N=6`, `RERANK_MODEL=rerank-3-lite` as config. On timeout/429/5xx/`RerankUnavailable`: return first 6 in RRF order with `rerank_score=None` and `degraded=True`. Emit a spend record callback (no ledger write here). Cassette/replay support as in E1-T5.

Out of scope: the gate (E1-T8), fine-tuning, batching.

## Acceptance criteria
- [ ] Given a stub reranker that reverses the order of 30 candidates, when called, then exactly 6 passages return sorted by `rerank_score` descending and `degraded=False`: `backend/tests/unit/test_rerank.py::test_top6_by_score`.
- [ ] Given the stub sleeps 1 s, when called with `RERANK_TIMEOUT_MS=700`, then it returns in < 800 ms with the first 6 RRF-ordered passages, `rerank_score is None`, `degraded=True`: `test_rerank.py::test_timeout_falls_back_to_rrf`.
- [ ] Given the stub returns 429 and separately 503, then the same fallback applies and no retry is made (stub call count 1): `test_rerank.py::test_http_errors_fall_back_no_retry`.
- [ ] Given fewer than 6 candidates, then all return and no error: `test_rerank.py::test_fewer_than_six`.
- [ ] Given a replay cassette recorded once, when run in PR CI mode, then 0 live calls are made: `test_rerank.py::test_replay_makes_no_live_calls`.
