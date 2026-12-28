---
key: "E4-T2"
title: "S2 eCFR Part 275 committed-file connector and ingest run-task"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E1-T2", "E1-T5", "E2-T8", "E2-T13"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#510-done-checks", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals", "deep-dive/09-observability.md#95-spend-control", "deep-dive/04-components-and-responsibilities.md#47-ecs-run-task-jobs-api-image-d18"]
issue: {"repo":"Keshav0375/FinAdvisor","number":395,"id":7043474637,"node_id":"I_kwDOSfd6OM8AAAABo9LkzQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/395"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
An `ingest` run-task reads the committed S2 eCFR Part 275 file, sections and chunks it, embeds only cache misses, and in one transaction writes chunks, an `ingest_jobs` row and an `outbox` row `IngestPublished`.

## Description
Why: "skeleton ships S2 (eCFR Part 275, committed)" (05 5.6, D10) and "Ingest of S2 yields chunks <= 512 tokens, embeddings gen 1, HNSW index ... A second ingest of identical bytes writes no new rows and embeds nothing" (05 5.10).

Build in `backend/src/ingest/`:
1. `backend/corpus/s2_ecfr_part275.xml` (all committed corpus files live under `backend/corpus/`, and `backend/Dockerfile` copies that folder into the `fa-api` image; or the eCFR download, gzip, committed with its fetch date and licence note) and `ecfr.py`: parse into sections with `section_path`.
2. `chunker.py`: chunk <= `CHUNK_MAX_TOKENS` (512) with section path; no contextual prefix here (arm A3 only, later: `gpt-6-luna` through `/llm/aux`).
3. `run.py`, started by `__main__.py` (`python -m src.ingest run --source s2`): claim an `ingest_jobs` row with `FOR UPDATE SKIP LOCKED` (`queued` -> `running`, set `claimed_at`, add 1 to `attempts`). The claim is a lease: "`ingest_jobs` with `SKIP LOCKED`, a lease and at most 3 attempts" (05 5.6). The run renews `claimed_at` after each batch; a `running` row whose `claimed_at` is older than `INGEST_LEASE_S` (default 600, ASSUMPTION) may be claimed again; after the 3rd attempt the job is `failed`. Then: bronze write by sha256 (full bronze/silver layer logic arrives in T3; this ticket may write the raw bytes with a thin local function T3 replaces), embed (cache check on `sha256(chunk)+model+dim`; only misses are embedded, with the embed client of E2-T8: `text-embedding-3-small`, `dimensions=1024`, through Kong on `/llm/embeddings`, no `input_type`), then one publish transaction: documents, `document_versions`, chunks, state `done`, `outbox` row `IngestPublished` (ids and hashes only). E1-T2 built only the constraints: this ticket writes the publish and range-merge code (deep-dive 05-1 5.13). The publish tx closes old rows, inserts new rows, flips status and bumps `corpus_epoch` last.
4. Model egress: the job holds `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key. In AWS the `ingest` run-task has two containers, a `kong` sidecar (`essential=false`) and the job (`essential=true`, `dependsOn` kong with condition `HEALTHY`); the task ends when the job ends (06 6.5). The job reaches its sidecar at `KONG_LLM_BASE_URL=http://localhost:8000/llm`, and the sidecar's `KONG_LLM_RATE_LIMIT_PER_MINUTE` is 600. Locally the job uses the compose Kong. The `kong` sidecar holds the key of the ingest OpenAI project, which has its own project limit ("it uses its own OpenAI project and key with a project limit (ADR-067)", 05 5.6); the job never sees it. The task definition is in the `jobs` stack (E7-T9), not in this ticket. If embedding still fails after the client retries, the job goes back to `queued` while `attempts` < 3 (05 5.9), else `failed`.
5. Runs as role `fa_worker`; tenant scope `public`; `document.licence_class` `us_gov` and `attribution_text` are set for S2.
6. Grants: the run embeds through the `llm_gateway` transport, which writes `llm_ledger`. E2-T13's migration grants `fa_worker` `SELECT, INSERT` on `llm_ledger` and adds its two RLS policies; this ticket adds no `llm_ledger` grant or policy. A new migration grants `fa_worker` INSERT on `ingest_jobs` and `outbox` if a policy and grant are missing ("each grant is in the migration of its ticket", 05 5.4). Update the expected grants in `backend/tests/integration/test_rls_roles.py`.
7. Budget: "Each batch reserves budget with its own uuid as `turn_id` and runs at most 2 min" (05 5.6, 09 9.5). Cut the embeds into batches that end within 2 min; each batch has its own uuid `turn_id`, passed to the gateway with the tenant (`public`), and goes through the `Budget` protocol of `backend/src/llm_gateway/budget.py` (`reserve`, `settle`; this is the reserve seam). E2-T13 provides the real reserve and settle, and the `fa_worker` budget grants. A refused reserve makes no paid call and leaves the job `queued`, and does not count as an attempt.

Out of scope: connector protocol and HTTP base (T3), relay (T7), quarantine (T8), synthetic firms (E4-T10). Live run: E9-T2.

From E1: `fa_worker` has only SELECT and UPDATE on `ingest_jobs` and `outbox` (migration 0003); step 6 adds INSERT.

## Tests
- Unit: none. The parser and the chunker run end to end in the integration file.
- Integration: `backend/tests/integration/test_ingest_s2.py`, `backend/tests/integration/test_rls_roles.py`, `tests/compose/check_compose.sh` (real Postgres; stub OpenAI)

## Acceptance criteria
- [ ] Given the committed S2 file on a migrated DB, when `python -m src.ingest run --source s2` finishes, then every chunk has <= 512 tokens, `embed_gen` = the tenant's `active_embed_gen` (model `text-embedding-3-small`), the `ingest_jobs` row is `done` and one `outbox` row `IngestPublished` exists (`backend/tests/integration/test_ingest_s2.py::test_s2_ingest_end_state`).
- [ ] Given a second run on identical bytes, then no new rows are written and the embed client is called 0 times (`test_ingest_s2.py::test_identical_bytes_noop`).
- [ ] Given a failure after chunking and before commit (injected), then no chunk, no outbox row and no `corpus_epoch` change exist (`test_ingest_s2.py::test_publish_is_one_transaction`).
- [ ] Given the `outbox` payload, then it contains only ids and hashes (no chunk text), validated against the event schema from T7 once present, else asserted by key allow-list (`test_ingest_s2.py::test_outbox_payload_no_text`).
- [ ] Given a changed second version, then the old ranges are closed and new rows are inserted; given A-B-A text, then A has two disjoint rows (`test_ingest_s2.py::test_range_merge_changed_version`).
- [ ] Given the same `version_key` with different bytes, then the old `system_range` is closed and a new row with the same `valid_range` is inserted (`test_ingest_s2.py::test_silent_edit_closes_system_range`).
- [ ] Given an empty database and a filled embedding cache, when the file is rebuilt, then the embed API is called only for cache misses (`test_ingest_s2.py::test_rebuild_embeds_only_misses`).
- [ ] Given a stub upstream and no `OPENAI_API_KEY` in the job's environment, when the run embeds, then every embed request goes to `KONG_LLM_BASE_URL` path `/llm/embeddings` with the consumer key, `model` `text-embedding-3-small` and `dimensions` 1024 (`test_ingest_s2.py::test_embeds_through_kong`).
- [ ] Given `/llm/embeddings` returns 503 on every attempt, then the job is `queued` and no chunk or outbox row exists (`test_ingest_s2.py::test_embed_failure_keeps_job_queued`).
- [ ] Given a `running` job with `claimed_at` older than `INGEST_LEASE_S`, then a second run claims it; a fresh one is not claimed; after 3 failed attempts the job is `failed` and is not claimed again (`test_ingest_s2.py::test_lease_and_three_attempts`).
- [ ] Given a corpus that needs two batches, then each batch has its own `turn_id`, its ledger rows carry it, and the reserve seam is called before the first embed of each batch; a refusing seam makes no embed call (`test_ingest_s2.py::test_batch_reservation_seam`).
- [ ] Given a migrated DB with the `llm_ledger` grant of E2-T13, when an ingest run as `fa_worker` embeds, then its `llm_ledger` rows exist and `fa_worker` can read them; `UPDATE` and `DELETE` on `llm_ledger` are refused (`backend/tests/integration/test_ingest_s2.py::test_worker_writes_ledger`).
- [ ] Given the built `fa-api` image, then `corpus/s2_ecfr_part275.xml` (or its gzip) is in its work directory and `python -m src.ingest run --source s2` reads it from there (`tests/compose/check_compose.sh`, corpus step).
- [ ] Given the new migration, then grants and policies on a migrated database equal the updated expected lists (`backend/tests/integration/test_rls_roles.py::test_grants_are_exact`, `::test_policies_are_exactly_the_expected_ones`).
