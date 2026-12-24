# E1-T7 rerank (for later tickets)
- `from src.retrieval.rerank import rerank_passages, RerankResult`
- `await rerank_passages(query, passages, client, settings) -> RerankResult(passages, degraded)`; passages in RRF order in.
- Success: top RERANK_TOP_N by score (ties keep RRF order), `rerank_score` set, `degraded=False`; an input `retrieval_degraded=True` stays.
- Failure: first RERANK_TOP_N in RRF order, `rerank_score=None`, `retrieval_degraded=True`, `degraded=True`. Never raises for provider faults.
- Caller's overall degraded = `RetrievalResult.degraded or RerankResult.degraded`.
- `gate(result.passages)`: scored -> thresholds; fallback -> answer=True, reason DEGRADED.
- `VoyageClient.rerank(query, docs) -> list[(index, score)]` (reply order; `[]` makes no call). Raises `RerankUnavailable` (in `src.retrieval.embeddings`, not interfaces.py).
- One try only; `voyage_post(..., max_attempts=None)` overrides VOYAGE_MAX_ATTEMPTS (embed unchanged).
- Spend: `on_spend("voyage", RERANK_MODEL, tokens)` on the VoyageClient, before the scores are validated.
- Settings (default): RERANK_MODEL rerank-3-lite, RERANK_TIMEOUT_MS 700, RERANK_TOP_N 6 (min 6, startup rejects less).
- Stub: MockTransport replying `{"data":[{"index":i,"relevance_score":s}],"usage":{"total_tokens":n}}`, one item per document; VOYAGE_API_KEY any ASCII.
- Cassette `tests/fixtures/cassettes/voyage_rerank.json` is HAND-MADE; the live API shape is UNVERIFIED (no key).

Landed: PR #470, merge commit 3dbbf08, GREEN by ad733ff9ac9a830b0 at d6f7a20. CI needed one rerun: test_migration_roundtrip compares pg_dump role order (fix is in E1-T10).
