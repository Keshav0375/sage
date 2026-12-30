---
key: "E2-T8"
title: "Replace Voyage embeddings with OpenAI embeddings through Kong"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T7"]
arch_refs: ["deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-056-embeddings-text-embedding-3-small-rerank-by-gpt-6-luna", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122"]
issue: {"repo":"Keshav0375/FinAdvisor","number":475,"id":7280063564,"node_id":"I_kwDOSfd6OM8AAAABsez0TA","url":"https://github.com/Keshav0375/FinAdvisor/issues/475"}
branch: "feat/E2-T8-openai-embeddings-through-kong"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/543"
updated: "2026-12-27"
---
## Summary
Documents and queries are embedded with `text-embedding-3-small` (1024 dimensions) through Kong `/llm/embeddings`, in a new embedding generation.

## Description
Arch: "`text-embedding-3-small` with `dimensions=1024` ... No `input_type`: documents and queries are embedded the same way" (ADR-056). "The change to this model is a new embedding generation: vectors of two models never mix" (05-1 5.14). Paths are relative to the FinAdvisor repo. No product code calls a provider directly: send through `KongTransport.post_json("embeddings", body, timeout_s)` (`backend/src/llm_gateway/transport.py`, E2-T6; E2-T7 records spend there from the response `usage`).

**Client** (`backend/src/retrieval/embeddings.py`)
- Add `EmbedClient(settings, transport, cache)`. `embed(texts)` is the query path: not cached, the whole call bounded by `EMBED_QUERY_TIMEOUT_MS`. `embed_documents(texts)` is the ingest path: cached, batches of `EMBED_BATCH_SIZE`, `EMBED_DOCUMENT_TIMEOUT_S` per batch, each batch written to the cache at once. (ASSUMPTION: two methods; arch names only `embed(texts)`.)
- Body, exactly: `{"model": EMBED_MODEL, "input": [...], "dimensions": EMBED_DIM}`. No `input_type`.
- Retry 429, 5xx and transport errors: `EMBED_MAX_ATTEMPTS` calls in total, backoff `EMBED_BACKOFF_MS` doubling with jitter, inside the time limit. Other statuses are not retried. `post_json` does not retry (E2-T6 retries only in `gateway.py`), so this client does; it raises `httpx.HTTPStatusError` or `httpx.TransportError`.
- Every final failure (`httpx.HTTPError`, a bad body, a timeout) raises `EmbedUnavailable`, so the retriever runs full-text only with `retrieval_degraded`. A wrong vector length raises `EmbedDimMismatch` as today.
- Cache key: `sha256(text):model:dim` under `embeddings/` (`cache_key(text, model, dim)`). Keep `EmbeddingCache`, `InMemoryEmbeddingCache`, `S3EmbeddingCache` and the handling of bad or failing cache entries.
- `interfaces.py`: delete `InputType`; `Embedder` has `embed(texts)` only. `retriever.py` calls `embed([query])`.

**OR-word search without a query vector** (`backend/src/retrieval/retriever.py`). Arch (12.2 stage 5): "then FTS-only with OR words (not all words) and `retrieval_degraded`" (also 12.12). Today `_FTS` uses `websearch_to_tsquery('simple', :query)`, which needs every word.
- When there is no query vector (`EmbedUnavailable`), the FTS leg matches any word: `CAST(replace(CAST(plainto_tsquery('simple', :query) AS text), '&', '|') AS tsquery)`. Ranking stays `ts_rank`, then `tenant_id, id`. `plainto_tsquery` reads no operators, so `-` or quotes in a question stay plain text.
- With a query vector nothing changes: the hybrid statement, and the FTS-only statement used after a dense statement timeout, still need all words (ASSUMPTION: the arch names OR words only for a missing embedding).
- A question with no word gives no rows. Put a `shortcut:` comment: OR over common words ranks many rows; revisit if the leg hits `RETRIEVAL_TIMEOUT_MS`.

**What stays until E2-T9.** Rerank still works on the old provider after this ticket: `VoyageClient` shrinks to `rerank` only (E2-T9 removes it), with the same constructor and `rerank` signature, so `rerank.py` and `test_rerank.py` do not change. `voyage_post` becomes one try (E2-T9 deletes it). `VOYAGE_API_KEY` and `VOYAGE_BASE_URL` stay until E2-T9 removes them. Remove `VOYAGE_MAX_ATTEMPTS` and `VOYAGE_BACKOFF_MS` now.

**Config** (`backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`)
- `EMBED_MODEL` default `text-embedding-3-small`; `EMBED_DIM=1024`; new `EMBED_MAX_ATTEMPTS=3` (1-10) and `EMBED_BACKOFF_MS=100` (>= 0); `EMBED_BATCH_SIZE=64`, `EMBED_QUERY_TIMEOUT_MS=350`, `EMBED_DOCUMENT_TIMEOUT_S=30` unchanged. All have defaults, so no new CI or test env is needed. 
- One shared value again: E2-T5 set the `kong` service's `EMBED_MODEL` to a literal. In `docker-compose.yml` change it to `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`; set `.env.example` `EMBED_MODEL=text-embedding-3-small`; if `EMBED_MODEL` is in `KONG_ONLY_KEYS` (`backend/tests/test_settings.py`), remove it (it is a Settings field). Add to `tests/compose/check_compose.sh`: with `EMBED_MODEL=probe-embed-model` in the shell, `docker compose config --format json` shows that value in both `api` and `kong`. Developers update `EMBED_MODEL` in their local `.env`.

**Migration** (new `backend/migrations/versions/<NNNN>_openai_embed_generation.py`: the next free migration number, `down_revision` = the head at that time; never edit `0002`)
- Upgrade: insert generation 2 (`text-embedding-3-small`, 1024, `active`); create partial HNSW index `chunks_embedding_gen2_hnsw` (same options as gen 1, `WHERE kind = 'child' AND embed_gen = 2`); set all `tenants.active_embed_gen` to 2 and the column default to 2; set generation 1 to `retired`, so `rollback` cannot point queries of the new model at old vectors (ASSUMPTION).
- `embedding_generations` and `tenants` have FORCE RLS: lift and restore it inside the migration, as `generations.owner_sql` does.
- Downgrade: restore gen 1 `active`, the default 1 and the pointers; drop the index; delete the gen 2 row (it fails if gen 2 chunks exist, which is intended).

**Local data.** No product code writes chunks yet, so there are no real vectors to re-embed. An existing volume is upgraded by the `migrate` service on `docker compose up`; `docker compose down -v` is the clean start. Hand-inserted gen 1 rows stay and are invisible. E4 ingest embeds into the active generation. Old cache entries are never hit (new key).

**Delete:** `backend/scripts/spikes/s_v1_voyage.py`, `backend/tests/spikes/test_s_v1_script.py` (keep `docs/spikes/S-V1.md`; `test_spike_result_files.py` reads it), `backend/tests/unit/test_voyage_embed.py` (replaced by `test_embed.py`).

**Change (tests and pins)**
- Move the pinned head to the new revision: `backend/tests/test_migrations.py` `HEAD`, `tests/compose/check_compose.sh`, `backend/tests/docker/check_image.sh`.
- `tests/integration/test_v3_schema.py`: seed rows (now two), default of `active_embed_gen` `2`, the test chunk row's `embed_gen` `2` (and so the worlds built from it), its own extra generation becomes `3`.
- `tests/integration/test_generations.py`: the old generation is now 2 and the new one 3 (register, pointer and `PASSED`); the rebuild test uses `EmbedClient`. `test_retrieval_sql.py`: `FakeEmbedder.embed(texts)`; its extra generation becomes 3. `unit/test_generations_sql.py`: model literals.
- `tests/integration/test_embedding_cache_s3.py`: rewrite for `EmbedClient` (same 3 tests); if you add integration tests elsewhere, raise the count in `test_service_gate.py` `ADDED_INTEGRATION`.
- `tests/test_settings.py`: drop the cases for the two removed keys, add the two new defaults.
- `docs/` and `README.md`/`CLAUDE.md` lines that describe embeddings.

Out of scope: rerank (E2-T9), ingest (E4), fitting or quality checks (E5-T10). Live run with real OpenAI: E9-T1.

## Tests
- Unit: `backend/tests/unit/test_embed.py`
- Integration: `backend/tests/integration/test_retrieval_sql.py`, `test_v3_schema.py`, `test_generations.py`, `test_embedding_cache_s3.py` (same folder), `tests/compose/check_compose.sh`

## Acceptance criteria
- [ ] Given a capturing transport, when `embed` and `embed_documents` run, then each body is exactly `model`, `input`, `dimensions: 1024` with no `input_type` (`backend/tests/unit/test_embed.py::test_request_body`); with cassette `backend/tests/fixtures/cassettes/openai_embeddings.json` (new, URL `http://localhost:8000/llm/embeddings`) the vectors come back in input order with 0 live calls (`::test_replay`).
- [ ] Given the same text twice on the document path, then one call is made and the cache key holds the sha256, the model and the dim (`test_embed.py::test_cache_key_and_hit`); the query path is never cached (`::test_query_not_cached`).
- [ ] Given 429 three times, a transport error, a bad body or a call over `EMBED_QUERY_TIMEOUT_MS`, then `EmbedUnavailable` is raised (`test_embed.py::test_failures_are_unavailable`, parametrised) and the retriever returns the full-text result with `degraded=True` (`tests/integration/test_retrieval_sql.py::test_degrades_to_fts_only`).
- [ ] Given an embedder raising `EmbedUnavailable` and a question whose words are only partly in a chunk, then the chunk is returned with `degraded=True`; with a working embedder the statement still uses `websearch_to_tsquery`; a question of `-custody "rule` raises nothing (`tests/integration/test_retrieval_sql.py::test_or_words_without_vector`).
- [ ] Given a migrated database, then generations are `1|voyage-4|1024|retired` (the replaced model) and `2|text-embedding-3-small|1024|active`, the gen 2 index exists, and a new tenant points at 2 (`tests/integration/test_v3_schema.py::test_keys_checks_and_defaults`); upgrade, downgrade, upgrade succeeds (`test_generations.py::test_downgrade_of_0005`).
- [ ] With `EmbedClient` and the S3 cache, a second run makes 0 calls and a corrupt object is embedded again (`tests/integration/test_embedding_cache_s3.py::test_second_run_zero_calls`, `::test_corrupt_object_is_reembedded`).
- [ ] `tests/compose/check_compose.sh` fails if `api` and `kong` get different `EMBED_MODEL` values (the probe check; restoring the literal makes it fail).
- [ ] `make test-unit`, `make test-integration`, `python scripts/fit_gate.py --check`, `python scripts/check_gate_committed.py` and `tests/compose/check_compose.sh` pass; `git grep -nE 'VOYAGE_(MAX_ATTEMPTS|BACKOFF_MS)|s_v1_voyage\.py' -- backend/src backend/tests docker-compose.yml .env.example` prints nothing (these are removed).
