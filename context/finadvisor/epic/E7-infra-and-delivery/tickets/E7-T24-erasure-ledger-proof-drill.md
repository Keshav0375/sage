---
key: "E7-T24"
title: "Erasure ledger, erase_subject, proof and drill"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T9", "E1-T3", "E7-T7", "E4-T7", "E7-T9"]
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/06-interfaces-and-contracts.md#69-erasure-and-cell-directory", "decision-logs.md#adr-047-erasure-lighter-variant", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: {"repo":"Keshav0375/FinAdvisor","number":403,"id":7043482131,"node_id":"I_kwDOSfd6OM8AAAABo9MCEw","url":"https://github.com/Keshav0375/FinAdvisor/issues/403"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`erase_subject()` plus an S3 and warehouse erase and an `erasure_proof` row prove a document is gone from every store: 0 rows, no Valkey cache key and no S3 key that holds the id.

## Description
Why: "Scope (v3): a demo-grade, provable deletion for a document or source subject; no signed receipts, no canary drill, no cross-system attestation" (05-1 5.15). Order, from 5.15:
1. `erasure_ledger` row first (append-only, salted hash of `doc_key` and `sha256`, no content), with an uncached write guard in the ingest path.
2. Then, **before** any erasing, write a tombstone (hashes and ids only) to `erasure/tombstones/` in the persist bucket of the same account (versioned; it stays when an environment is destroyed). If the write fails, stop: nothing is erased. E8-T8 replays it, so it holds `tenant_id`, `request_id`, `requested_at`, the two hashes and the document id. ASSUMPTION: the hash salt is a secret that survives a database restore.
   `ERASURE_HASH_SALT` (name ASSUMPTION): this ticket adds the SSM SecureString to `terraform/core/` (random in the demo; E8-T13 takes it from a GitHub `prod` secret), the secret to the `ingest` definition in `terraform/jobs/` and the grant to the ingest execution role, adds it to `Settings` and `.env.example`, and updates `test_container_env` (E7-T9). The ingest guard and `src.erasure` fail to start without it. E7-T25 gives it to the erasure drill.
3. `erase_subject(tenant_id, doc_key)`, the one `SECURITY DEFINER` function (owner `fa_owner`, fixed `search_path`, EXECUTE to `fa_worker`), deletes `chunks`, `document_versions`, `documents`, `quarantine_items`, then the CLI runs `VACUUM` of the touched tables (outside the function, because `VACUUM` cannot run in one; the grant this needs is in this ticket's migration, ASSUMPTION).
4. Write one `cache.purge` outbox row (own aggregate; all tenants for a public document). The worker (E4-T7) purges Valkey twice and sets `published_at`.
5. In the data bucket (`BRONZE_BUCKET`), delete `bronze/`, `silver/`, `quarantine/` objects including all versions and delete markers, rewrite `events/` Parquet partitions without the subject and rebuild gold; delete the bronze-cache and embedding-cache entries in the persist bucket.
6. Probe: wait until the `cache.purge` row has `published_at` (this is the Valkey check; the proof job never connects to Valkey), probe the other stores and write one `erasure_proof` row.

Build: migration for `erase_subject()` and the two tables only if E1-T2 did not create them (check; do not duplicate); `backend/src/erasure/` with `erase.py` (`python -m src.erasure run --tenant T --doc-key K`, started by `__main__.py`; `T` is the tenant id and `K` the `doc_key` of the document, the two arguments of `erase_subject`; both are required), the ingest write guard (`ingest/guard.py`, reads `erasure_ledger` each call, matches on salted hash of `doc_key` or `sha256`), and `probe.py` (waits up to `ERASURE_PURGE_WAIT_S`, default 600, ASSUMPTION, for `published_at`, else fails with no proof row; Postgres counts = 0 per table; S3 key listing with versions contains no id; Athena `corpus_stats` = 0 for the subject; persist-bucket caches). The proof row is written only when every probe passes; a rerun after interruption is idempotent. Not claimed: provider-side retention and Langfuse Cloud traces. Backups: none in the demo; in prod erased data can live in backups for up to 14 days.

The workflow `erasure-drill` lives in E7-T25; this ticket supplies the CLI it calls. An `ErasureCompleted` event is emitted through the outbox (ids and hashes only).

Out of scope: replay after a restore (E8-T8), signed receipts, canary drill, reconciliation, HTTP deletion API, Langfuse trace delete.

live run: E9-T5.

From E1: (a) `fa_worker` has only INSERT on `erasure_ledger` (migration 0003), and the write guard reads it, so this ticket's migration grants SELECT. (b) The code has no delete for the S3 embedding cache (`S3EmbeddingCache` in `src/retrieval/embeddings.py` has only get and put; objects are under `embeddings/` in `PERSIST_BUCKET`, keyed by `sha256(chunk)+model+dim` once E2-T8 is in), so step 5 must add it.

## Tests
- Unit: none. Each behaviour needs Postgres or S3.
- Integration: `backend/tests/integration/test_erasure.py` (Postgres, moto S3, stubbed Athena), `backend/tests/integration/test_roles_erasure.py`
- Plan / workflow: `tests/infra/test_jobs_plan.py`

## Acceptance criteria
- [ ] Given an ingested S2 document, when erase runs, then rows are 0 in `chunks`, `document_versions`, `documents`, `quarantine_items` and no S3 key or object version under `bronze/`, `silver/`, `quarantine/`, `events/` and the persist caches contains the id; one `erasure_proof` row exists (`backend/tests/integration/test_erasure.py::test_probe_zero_everywhere`).
- [ ] Given the `erasure_ledger` row, when the same bytes are ingested again, then the write guard refuses them and no row or object is created (`test_erasure.py::test_ledger_blocks_reingest`).
- [ ] Given an erase run, then the tombstone object exists under `erasure/tombstones/` with hashes and ids only before the first row is deleted; with the S3 put failing, no row is deleted (`test_erasure.py::test_tombstone_before_erase`, moto).
- [ ] Given an erase run, then one `cache.purge` row exists; no proof row is written while its `published_at` is null, and `backend/src/erasure/` imports no Valkey client (`test_erasure.py::test_proof_waits_for_purge`).
- [ ] Given a crash after the ledger row, when erase reruns, then it completes and writes exactly one proof row; a failing probe writes no proof row (`test_erasure.py::test_idempotent_and_proof_only_on_pass`).
- [ ] Given `fa_app`, then it cannot EXECUTE `erase_subject`; given any other `SECURITY DEFINER` function, CI fails (`backend/tests/integration/test_roles_erasure.py::test_execute_grants_and_single_definer`).
- [ ] Given the ledger row contents, then it holds only hashes and `request_id` (no `doc_key` plaintext) (`test_erasure.py::test_ledger_hashes_only`).
- [ ] Given `python -m src.erasure run` without `--tenant` or without `--doc-key`, then it exits 2 and no row changes (`test_erasure.py::test_run_requires_tenant_and_doc_key`).
- [ ] Given the demo plan JSON, then `core` has the `ERASURE_HASH_SALT` SecureString, the `ingest` job container takes it as a secret and its execution role can read it (`tests/infra/test_jobs_plan.py::test_container_env`).
- [ ] Given a stubbed Athena that returns a `corpus_stats` count above 0 for the subject, then the probe fails and no `erasure_proof` row is written; with 0 it passes (`backend/tests/integration/test_erasure.py::test_athena_probe`).
