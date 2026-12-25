---
key: "E4-T2"
title: "S2 eCFR Part 275 committed-file connector and ingest run-task"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E1-T2", "E1-T5"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#510-done-checks", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-edge-only-d22-r4", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":395,"id":7043474637,"node_id":"I_kwDOSfd6OM8AAAABo9LkzQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/395"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
An `ingest` run-task reads the committed S2 eCFR Part 275 file, sections and chunks it, embeds only cache misses, and in one transaction writes chunks, an `ingest_jobs` row and an `outbox` row `IngestPublished`.

## Description
Why: "skeleton ships S2 (eCFR Part 275, committed)" (05 5.6, D10) and "Ingest of S2 yields chunks <= 512 tokens, embeddings gen 1, HNSW index ... A second ingest of identical bytes writes no new rows and embeds nothing" (05 5.10).

Build in `backend/src/ingest/`:
1. `corpus/s2_ecfr_part275.xml` (or the eCFR download, gzip, committed with its fetch date and licence note) and `ecfr.py`: parse into sections with `section_path`.
2. `chunker.py`: chunk <= `CHUNK_MAX_TOKENS` (512) with section path; no contextual prefix here (arm A3 only, later: `gpt-6-luna` through `/llm/aux`).
3. `run.py` (`python -m ingest run --source s2`): claim an `ingest_jobs` row (`queued` -> `running`), bronze write by sha256 (full bronze/silver layer logic arrives in T3; this ticket may write the raw bytes with a thin local function T3 replaces), embed (cache check on `sha256(chunk)+model+dim`; only misses are embedded, with the embed client of E2-T11: `text-embedding-3-small`, `dimensions=1024`, through Kong on `/llm/embeddings`, no `input_type`), then one publish transaction: documents, `document_versions`, chunks, state `done`, `outbox` row `IngestPublished` (ids and hashes only). E1-T2 built only the constraints: this ticket writes the publish and range-merge code (deep-dive 05-1 5.13). The publish tx closes old rows, inserts new rows, flips status and bumps `corpus_epoch` last.
4. Model egress: the job holds `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key. In AWS the `ingest` run-task has two containers, a `kong` sidecar (`essential=false`) and the job (`essential=true`, `dependsOn` kong with condition `HEALTHY`); the task ends when the job ends (06 6.5). Locally the job uses the compose Kong. The task definition is E7's, not this ticket. If embedding still fails after the client retries, the job stays `queued` (05 5.9).
5. Runs as role `fa_worker`; tenant scope `public`; `document.licence_class` and `attribution_text` are set for S2.
6. Ledger grant: the run embeds through the `llm_gateway` transport, which writes `llm_ledger` and reads the month total, and migration 0003 allows INSERT to `fa_app` only. A new migration grants `SELECT, INSERT` on `llm_ledger` to `fa_worker` and adds the two RLS policies (FORCE RLS refuses a bare grant). Update the expected grants in `backend/tests/integration/test_rls_roles.py`.

Out of scope: connector protocol and HTTP base (T3), relay (T7), quarantine (T8), synthetic firms (T11).

From E1: open question: `fa_worker` has only SELECT and UPDATE on `ingest_jobs` and `outbox` (migration 0003), and this ticket writes rows to both; does a new migration here grant INSERT?

## Acceptance criteria
- [ ] Given the committed S2 file on a migrated DB, when `ingest run --source s2` finishes, then every chunk has <= 512 tokens, `embed_gen` = the tenant's `active_embed_gen` (model `text-embedding-3-small`), the `ingest_jobs` row is `done` and one `outbox` row `IngestPublished` exists (`backend/tests/integration/test_ingest_s2.py::test_s2_ingest_end_state`).
- [ ] Given a second run on identical bytes, then no new rows are written and the embed client is called 0 times (`test_ingest_s2.py::test_identical_bytes_noop`).
- [ ] Given a failure after chunking and before commit (injected), then no chunk, no outbox row and no `corpus_epoch` change exist (`test_ingest_s2.py::test_publish_is_one_transaction`).
- [ ] Given the `outbox` payload, then it contains only ids and hashes (no chunk text), validated against the event schema from T7 once present, else asserted by key allow-list (`test_ingest_s2.py::test_outbox_payload_no_text`).
- [ ] Given a changed second version, then the old ranges are closed and new rows are inserted; given A-B-A text, then A has two disjoint rows (`test_ingest_s2.py::test_range_merge_changed_version`).
- [ ] Given the same `version_key` with different bytes, then the old `system_range` is closed and a new row with the same `valid_range` is inserted (`test_ingest_s2.py::test_silent_edit_closes_system_range`).
- [ ] Given an empty database and a filled embedding cache, when the file is rebuilt, then the embed API is called only for cache misses (`test_ingest_s2.py::test_rebuild_embeds_only_misses`).
- [ ] Given a stub upstream and no `OPENAI_API_KEY` in the job's environment, when the run embeds, then every embed request goes to `KONG_LLM_BASE_URL` path `/llm/embeddings` with the consumer key, `model` `text-embedding-3-small` and `dimensions` 1024 (`test_ingest_s2.py::test_embeds_through_kong`).
- [ ] Given `/llm/embeddings` returns 503 on every attempt, then the job is `queued` and no chunk or outbox row exists (`test_ingest_s2.py::test_embed_failure_keeps_job_queued`).
- [ ] Given a migrated DB, when an ingest run as `fa_worker` embeds, then its `llm_ledger` rows exist and `fa_worker` can read the month total; `UPDATE` and `DELETE` on `llm_ledger` are refused (`backend/tests/integration/test_ingest_s2.py::test_worker_writes_ledger`).
