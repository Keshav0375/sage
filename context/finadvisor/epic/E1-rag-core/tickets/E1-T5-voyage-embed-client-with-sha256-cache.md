---
key: "E1-T5"
title: "Add Voyage voyage-4 embed client with sha256 embedding cache"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E1-T1","E1-T2"]
arch_refs: ["deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations","deep-dive/11-tech-stack.md#112-data","decision-logs.md#adr-046"]
issue: {"repo":"Keshav0375/FinAdvisor","number":387,"id":7043466976,"node_id":"I_kwDOSfd6OM8AAAABo9LG4A","url":"https://github.com/Keshav0375/FinAdvisor/issues/387"}
branch: "feat/E1-T5-voyage-embed-client"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/467"
updated: "2026-12-24"
---
## Summary
`embed(texts, input_type)` calls Voyage `voyage-4` at dim 1024 and skips texts whose `sha256(chunk)+model` is already cached.

## Description
Existing (kept by E0-T16): `backend/src/config.py`, `.env.example`, `backend/tests/helpers/http_replay.py` (`replay` fixture). The v2 `backend/src/retrieval/**` is deleted; create `backend/src/retrieval/{__init__,embeddings}.py` anew. `VOYAGE_API_KEY` was removed from `Settings` and `.env.example` by E0-T16; this ticket puts it back (`SecretStr`, plus `EMBED_MODEL`, `EMBED_DIM`, `PERSIST_BUCKET`). E0-T16 removed `voyageai` (pillow CVE-2026-137940, no fix yet): this ticket re-adds `voyageai` plus the `voyageai.*` mypy override, and must clear pillow CVE-2026-137940 in pip-audit. Also add `boto3` (main) and `moto` (dev) to `backend/pyproject.toml` and the lockfile for the S3 cache and its test. Quote 12 table: "Embedding cache | S3 bootstrap persist bucket | `sha256(chunk)+model` | none | ingest side only, rebuilds embed misses only"; 12.1: "`embed(texts, input_type)`, `rerank(query, docs)`; direct egress, not through Kong".

Build:
- `VoyageClient.embed(texts: list[str], input_type: Literal["query","document"]) -> list[list[float]]`; model from `EMBED_MODEL` (default `voyage-4`), dimension `EMBED_DIM=1024` (use the value E1-T1 confirmed); batch size and retry with backoff on 429/5xx (max 3 tries, jittered); timeout knob; the API key from env (`VOYAGE_API_KEY`, SSM at runtime). Verify returned length equals `EMBED_DIM` or raise.
- Cache for `input_type="document"`: key `sha256(chunk_text)+":"+model`; a `EmbeddingCache` protocol with an S3 implementation (bucket `PERSIST_BUCKET`, prefix `embeddings/`) and an in-memory/filesystem one for tests and local. Query embeds are not cached.
- Spend: each live call emits a record (provider, model, tokens) through a callback so E2-T6 can write `llm_ledger`; no ledger write here.
- On final failure raise `EmbedUnavailable` (the retrieval layer degrades to FTS-only, 12.12).
- Record/replay: respects the cassette mode of E2-T6 if present; otherwise a plain injectable HTTP client so tests need no key.

Out of scope: chunking and ingest (E4-T2), generation switching (E1-T10), rerank (E1-T7).

## Acceptance criteria
- [ ] Given 3 texts of which 1 is cached, when `embed(..., "document")` runs against a stubbed Voyage, then the stub receives 2 texts and the result keeps input order: `backend/tests/unit/test_voyage_embed.py::test_cache_hit_skips_call`.
- [ ] Given a stub returning 1023-dim vectors, when embedding, then `EmbedDimMismatch` is raised: `test_voyage_embed.py::test_dim_mismatch_raises`.
- [ ] Given the stub returns 429 twice then 200, when embedding, then it succeeds after 3 calls; given 5xx four times, then `EmbedUnavailable`: `test_voyage_embed.py::test_retry_then_unavailable`.
- [ ] Given `input_type="query"`, when embedding twice with the same text, then 2 calls and nothing written to the cache: `test_voyage_embed.py::test_query_not_cached`.
- [ ] Given `.env.example`, when the E0-T16 key check runs, then every key in it is read by `config.py` or is a compose host port, and `Settings` exposes `voyage_api_key`: `backend/tests/test_settings.py::test_voyage_key_loaded`.
- [ ] Given the S3 cache implementation against a moto/localstack bucket, when the same chunk is embedded in a second process, then 0 Voyage calls: `backend/tests/integration/test_embedding_cache_s3.py::test_second_run_zero_calls`.
