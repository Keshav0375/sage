---
key: "E4-T10"
title: "Erasure ledger, erase_subject, proof and drill"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T9", "E1-T3", "E7-T5"]
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/06-interfaces-and-contracts.md#69-erasure-and-cell-directory", "decision-logs.md#adr-047-erasure-lighter-variant"]
issue: {"repo":"Keshav0375/FinAdvisor","number":403,"id":7043482131,"node_id":"I_kwDOSfd6OM8AAAABo9MCEw","url":"https://github.com/Keshav0375/FinAdvisor/issues/403"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
`erase_subject()` plus an S3 and warehouse erase and an `erasure_proof` row prove a document is gone from every store: 0 rows and no S3 key holds the id.

## Description
Why: "Scope (v3): a demo-grade, provable deletion for a document or source subject; no signed receipts, no canary drill, no ledger replay" (05-1 5.15). Steps quoted from 5.15: (1) `erasure_ledger` row first (append-only, salted hash of `doc_key` and `sha256`, no content), with an uncached write guard in the ingest path; (2) `erase_subject(tenant_id, doc_key)`, the one `SECURITY DEFINER` function (owner `fa_owner`, fixed `search_path`, EXECUTE to `fa_worker`) deleting `answer_cache` rows by `source_document_ids`, `chunks`, `document_versions`, `documents`, `quarantine_items`, then `VACUUM` of touched tables; (3) delete `bronze/`, `silver/`, `quarantine/` objects including all versions and delete markers, rewrite `events/` Parquet partitions without the subject and rebuild gold; (4) probe all stores and write one `erasure_proof` row; (5) delete the subject's bronze-cache and embedding-cache entries in the persist bucket.

Build: migration for `erase_subject()` and the two tables only if E1-T2 did not create them (check; do not duplicate); `backend/src/erasure/` with `erase.py` (`python -m erasure run --tenant T --doc-key K`), the ingest write guard (`ingest/guard.py`, reads `erasure_ledger` each call, matches on salted hash of `doc_key` or `sha256`), and `probe.py` (Postgres counts = 0 per table; `answer_cache` = 0; S3 key listing with versions contains no id; Athena `corpus_stats` = 0 for the subject; persist-bucket caches). The proof row is written only when every probe passes; a rerun after interruption is idempotent. Not claimed: provider-side retention, Langfuse Cloud traces, Postgres backups (none).

The workflow `erasure-drill` lives in E7-T13; this ticket supplies the CLI it calls. An `ErasureCompleted` event is emitted through the outbox (ids and hashes only).

Out of scope: signed receipts, canary drill, reconciliation, HTTP deletion API, Langfuse trace delete.

From E1: (a) open question: `fa_worker` has only INSERT on `erasure_ledger` (migration 0003), and the write guard reads it; does this ticket's migration grant SELECT? (b) The code has no delete for the S3 embedding cache (`S3EmbeddingCache` in `src/retrieval/embeddings.py` has only get and put; objects are under `embeddings/` in `PERSIST_BUCKET`, keyed by `sha256(chunk)+model+dim` once E2-T11 is in), so step 5 must add it.

## Acceptance criteria
- [ ] Given an ingested S2 document, when erase runs, then rows are 0 in `chunks`, `document_versions`, `documents`, `quarantine_items`, `answer_cache` and no S3 key or object version under `bronze/`, `silver/`, `quarantine/`, `events/` and the persist caches contains the id; one `erasure_proof` row exists (`backend/tests/integration/test_erasure.py::test_probe_zero_everywhere`).
- [ ] Given the `erasure_ledger` row, when the same bytes are ingested again, then the write guard refuses them and no row or object is created (`test_erasure.py::test_ledger_blocks_reingest`).
- [ ] Given a crash after the ledger row, when erase reruns, then it completes and writes exactly one proof row; a failing probe writes no proof row (`test_erasure.py::test_idempotent_and_proof_only_on_pass`).
- [ ] Given `fa_app`, then it cannot EXECUTE `erase_subject`; given any other `SECURITY DEFINER` function, CI fails (`backend/tests/integration/test_roles_erasure.py::test_execute_grants_and_single_definer`).
- [ ] Given the ledger row contents, then it holds only hashes and `request_id` (no `doc_key` plaintext) (`test_erasure.py::test_ledger_hashes_only`).
