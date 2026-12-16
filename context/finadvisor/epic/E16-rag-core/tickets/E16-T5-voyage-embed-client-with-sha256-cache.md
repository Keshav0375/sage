---
key: "E16-T5"
title: "Add Voyage voyage-4 embed client with sha256 embedding cache"
epic: "E16"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E16-T1", "E16-T2"]
arch_refs: ["deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations", "deep-dive/11-tech-stack.md#112-data", "decision-logs.md#adr-046"]
issue: {"repo":"Keshav0375/FinAdvisor","number":387,"id":7043466976,"node_id":"I_kwDOSfd6OM8AAAABo9LG4A","url":"https://github.com/Keshav0375/FinAdvisor/issues/387"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
`embed(texts, input_type)` calls Voyage `voyage-4` at dim 1024 and skips texts whose `sha256(chunk)+model` is already cached.

## Description
Existing: `backend/src/retrieval/embeddings.py` (v2 embedder; replace its provider). Quote 12 table: "Embedding cache | S3 bootstrap persist bucket | `sha256(chunk)+model` | none | ingest side only, rebuilds embed misses only"; 12.1: "`embed(texts, input_type)`, `rerank(query, docs)`; direct egress, not through Kong".

Build:
- `VoyageClient.embed(texts: list[str], input_type: Literal["query","document"]) -> list[list[float]]`; model from `EMBED_MODEL` (default `voyage-4`), dimension `EMBED_DIM=1024` (use the value E16-T1 confirmed); batch size and retry with backoff on 429/5xx (max 3 tries, jittered); timeout knob; the API key from env (`VOYAGE_API_KEY`, SSM at runtime). Verify returned length equals `EMBED_DIM` or raise.
- Cache for `input_type="document"`: key `sha256(chunk_text)+":"+model`; a `EmbeddingCache` protocol with an S3 implementation (bucket `PERSIST_BUCKET`, prefix `embeddings/`) and an in-memory/filesystem one for tests and local. Query embeds are not cached.
- Spend: each live call emits a record (provider, model, tokens) through a callback so E15-T3 can write `llm_ledger`; no ledger write here.
- On final failure raise `EmbedUnavailable` (the retrieval layer degrades to FTS-only, 12.12).
- Record/replay: respects the cassette mode of E15-T3 if present; otherwise a plain injectable HTTP client so tests need no key.

Out of scope: chunking and ingest (E17-T2), generation switching (E16-T10), rerank (E16-T7).

## Acceptance criteria
- [ ] Given 3 texts of which 1 is cached, when `embed(..., "document")` runs against a stubbed Voyage, then the stub receives 2 texts and the result keeps input order: `backend/tests/unit/test_voyage_embed.py::test_cache_hit_skips_call`.
- [ ] Given a stub returning 1023-dim vectors, when embedding, then `EmbedDimMismatch` is raised: `test_voyage_embed.py::test_dim_mismatch_raises`.
- [ ] Given the stub returns 429 twice then 200, when embedding, then it succeeds after 3 calls; given 5xx four times, then `EmbedUnavailable`: `test_voyage_embed.py::test_retry_then_unavailable`.
- [ ] Given `input_type="query"`, when embedding twice with the same text, then 2 calls and nothing written to the cache: `test_voyage_embed.py::test_query_not_cached`.
- [ ] Given the S3 cache implementation against a moto/localstack bucket, when the same chunk is embedded in a second process, then 0 Voyage calls: `backend/tests/integration/test_embedding_cache_s3.py::test_second_run_zero_calls`.
