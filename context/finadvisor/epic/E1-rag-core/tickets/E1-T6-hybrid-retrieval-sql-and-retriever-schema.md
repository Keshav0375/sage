---
key: "E1-T6"
title: "Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E1-T3","E1-T4","E1-T5"]
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security","deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9","decision-logs.md#adr-049"]
issue: {"repo":"Keshav0375/FinAdvisor","number":389,"id":7043468999,"node_id":"I_kwDOSfd6OM8AAAABo9LOxw","url":"https://github.com/Keshav0375/FinAdvisor/issues/389"}
branch: null
pr: "https://github.com/Keshav0375/FinAdvisor/pull/466"
updated: "2026-12-24"
---
## Summary
`Retriever.retrieve(principal, query, as_of)` runs one SQL statement (dense + FTS, RRF k=60, as_of hard filter, active generation) under RLS and returns the frozen `Passage` list.

## Description
Existing: nothing; the v2 `backend/src/retrieval/**` is deleted, so create `backend/src/retrieval/{retriever.py,schema/passage.v1.json}` anew next to E1-T5's `embeddings.py`. `principal` is the `Principal` type of E1-T4. This ticket freezes the `Retriever` result schema consumed by E2-T10, E5-T1 and E1-T7.

Interface (12.1): `retrieve(principal, query, as_of) -> list[Passage]` with `Passage(chunk_id, doc_version, section_path, text, rrf, rerank_score | None, parent_id, retrieval_degraded: bool)`; plus a result envelope `RetrievalResult(passages, degraded: bool)`. Freeze as a pydantic model with `model_config = {"frozen": True}` and a JSON schema file `backend/src/retrieval/schema/passage.v1.json` checked by test.

Implement the statement of 5.12 verbatim in shape: CTEs `dense` and `fts` (child chunks, `embed_gen = <G>`, `valid_range @> $5::date AND upper_inf(system_range)`), `UNION ALL`, `sum(1.0 / (60 + r))` with `RRF_K=60`, `LIMIT $4` (30 candidates). `<G>` is `tenants.active_embed_gen` read from the DB and inlined as an integer literal (`int()` cast), not a bind parameter, so the partial HNSW index is used. Per transaction `SET LOCAL hnsw.ef_search = 40` (`HNSW_EF_SEARCH`) and `SET LOCAL hnsw.iterative_scan = relaxed_order` (UNCONFIRMED flag: wrap so an unknown GUC does not fail; log). `SET LOCAL statement_timeout` = `RETRIEVAL_TIMEOUT_MS=400`; on timeout run the FTS leg alone and set `degraded`. If embedding fails (`EmbedUnavailable`), FTS-only and `degraded`. Parent text: return the parent chunk's text for each hit by `(tenant_id, parent_id)`.

`$5` `as_of` comes from the caller (resolver, E2), never from a model; `as_of` is a required argument (no default inside the retriever).

Out of scope: rerank (E1-T7), gate (E1-T8), the as_of resolver, partial-index-on-current-rows experiment.

## Acceptance criteria
- [ ] Given a seeded DB (tenants A, B, public; versions with different `valid_range`), when retrieving with `as_of` inside version 1 vs version 2, then only the chunks valid on that date return: `backend/tests/integration/test_retrieval_sql.py::test_as_of_hard_filter`.
- [ ] Given a static scan of `backend/src/retrieval/`, when every SQL string is parsed, then each contains `valid_range @>` and `upper_inf(system_range)`: `backend/tests/unit/test_retrieval_static.py::test_every_sql_has_valid_range` (CI rule of 5.11).
- [ ] Given a chunk found by both legs and one found by only FTS, when ranked, then the first has a higher `rrf` = `1/(60+r1)+1/(60+r2)`: `test_retrieval_sql.py::test_rrf_k60_math`.
- [ ] Given a half-built generation 2 with rows and `active_embed_gen=1`, when retrieving, then no gen-2 chunk appears, and `EXPLAIN` of the dense leg uses the partial HNSW index: `test_retrieval_sql.py::test_active_generation_only_and_hnsw_used`.
- [ ] Given `statement_timeout` is exceeded by the dense leg (a `pg_sleep` stub) or `EmbedUnavailable`, when retrieving, then FTS-only results return with `degraded=True`: `test_retrieval_sql.py::test_degrades_to_fts_only`.
- [ ] Given `Passage` serialised, then it validates against `passage.v1.json` and any field rename fails: `backend/tests/unit/test_passage_schema.py::test_schema_frozen`.
