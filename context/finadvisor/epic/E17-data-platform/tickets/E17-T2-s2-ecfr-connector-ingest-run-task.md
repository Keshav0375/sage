---
key: "E17-T2"
title: "S2 eCFR Part 275 committed-file connector and ingest run-task"
epic: "E17"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E16-T2", "E16-T5"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#510-done-checks", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046"]
issue: {"repo":"Keshav0375/FinAdvisor","number":395,"id":7043474637,"node_id":"I_kwDOSfd6OM8AAAABo9LkzQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/395"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
An `ingest` run-task reads the committed S2 eCFR Part 275 file, sections and chunks it, embeds only cache misses, and in one transaction writes chunks, an `ingest_jobs` row and an `outbox` row `IngestPublished`.

## Description
Why: "skeleton ships S2 (eCFR Part 275, committed)" (05 5.6, D10) and "Ingest of S2 yields chunks <= 512 tokens, embeddings gen 1, HNSW index ... A second ingest of identical bytes writes no new rows and embeds nothing" (05 5.10).

Build in `backend/src/ingest/`:
1. `corpus/s2_ecfr_part275.xml` (or the eCFR download, gzip, committed with its fetch date and licence note) and `ecfr.py`: parse into sections with `section_path`.
2. `chunker.py`: chunk <= `CHUNK_MAX_TOKENS` (512) with section path; no contextual prefix here (arm A3 only, later).
3. `run.py` (`python -m ingest run --source s2`): claim an `ingest_jobs` row (`queued` -> `running`), bronze write by sha256 (full bronze/silver layer logic arrives in T3; this ticket may write the raw bytes with a thin local function T3 replaces), embed via the E16-T5 client (cache check on `sha256(chunk)+model`), then one publish transaction: documents, `document_versions`, chunks, state `done`, `outbox` row `IngestPublished` (ids and hashes only). The publish tx uses the range merge and bumps `corpus_epoch` last as built in E16-T2.
4. Runs as role `fa_worker`; tenant scope `public`; `document.licence_class` and `attribution_text` are set for S2.

Out of scope: connector protocol and HTTP base (T3), relay (T7), quarantine (T8), synthetic firms (T11).

## Acceptance criteria
- [ ] Given the committed S2 file on a migrated DB, when `ingest run --source s2` finishes, then every chunk has <= 512 tokens, `embed_gen` = 1, the `ingest_jobs` row is `done` and one `outbox` row `IngestPublished` exists (`backend/tests/integration/test_ingest_s2.py::test_s2_ingest_end_state`).
- [ ] Given a second run on identical bytes, then no new rows are written and the embed client is called 0 times (`test_ingest_s2.py::test_identical_bytes_noop`).
- [ ] Given a failure after chunking and before commit (injected), then no chunk, no outbox row and no `corpus_epoch` change exist (`test_ingest_s2.py::test_publish_is_one_transaction`).
- [ ] Given the `outbox` payload, then it contains only ids and hashes (no chunk text), validated against the event schema from T7 once present, else asserted by key allow-list (`test_ingest_s2.py::test_outbox_payload_no_text`).
