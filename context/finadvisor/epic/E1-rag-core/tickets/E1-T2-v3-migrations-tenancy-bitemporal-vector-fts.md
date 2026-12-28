---
key: "E1-T2"
title: "Add v3 Alembic migrations: tenants, bitemporal chunks, indexes"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E0-T13","E0-T16"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#53-tables","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#513-bitemporal-versioning","decision-logs.md#adr-049","decision-logs.md#adr-048"]
issue: {"repo":"Keshav0375/FinAdvisor","number":381,"id":7043461252,"node_id":"I_kwDOSfd6OM8AAAABo9KwhA","url":"https://github.com/Keshav0375/FinAdvisor/issues/381"}
branch: "feat/E1-T2-migrations-tenancy-bitemporal"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/462"
updated: "2026-12-24"
---
## Summary
New Alembic revisions after the `0001` baseline create every v3 table of 05 5.3 with tenant-first composite keys, bitemporal ranges, halfvec(1024) + HNSW, FTS and the EXCLUDE constraint.

## Description
Existing (kept by E0-T16): `backend/alembic.ini`, `backend/migrations/versions/0001_baseline.py` (E0-T9, from v2 `schema.sql`), `backend/src/db/session.py`. The v2 ORM `db/models.py` is deleted; this ticket adds no ORM models, only SQL migrations and `backend/tests/integration/test_v3_schema.py` (new). v3 changes are NEW revisions (`0002_...` onward); never edit `0001`. The `migrate` run-task runs as `fa_owner`.

Build, per 05 5.3 (quote: "All tenant tables: first key column `tenant_id uuid NOT NULL`; composite FKs start with `tenant_id`"):
- `tenants`: `id`, `slug` unique, `kind` CHECK in (`firm`,`public`,`eval`), `home_cell` default `use1-a`, `corpus_epoch`, `acl_version`, `active_embed_gen`, `llm_egress_ack boolean NOT NULL DEFAULT false`.
- `users`, `documents`, `document_versions` (`valid_range daterange`, `system_range tstzrange`, `status` in ingesting/active/superseded/quarantined/erased), `chunks` (`embedding halfvec(1024)`, `tsv` generated stored `to_tsvector('simple', section_path || ' ' || content)`, `tier_required` CHECK 1..3, `jurisdiction`, `embed_gen`, `valid_range`, `system_range`, `chunk_hash`, `kind`), `embedding_generations` (global, no tenant_id; seed gen 1 `voyage-4`, dim 1024, status `active`), `conversations`, `messages`, `turn_events`, `answer_cache` (UNLOGGED is an ASSUMPTION in the arch: use UNLOGGED), `ingest_jobs`, `outbox`, `quarantine_items`, `erasure_ledger`, `erasure_proof`, `llm_ledger`, `langfuse_usage`, `eval_scores`, `feedback`. Columns exactly as listed in 5.3.
- 5.12 indexes: HNSW on `embedding halfvec_cosine_ops` `m=16, ef_construction=64` partial `WHERE kind='child' AND embed_gen = 1`; GIN on `tsv`; btree `(tenant_id, document_id)`, `(tenant_id, parent_id)`, `(tenant_id, tier_required, jurisdiction)`, `(tenant_id, chunk_hash, embed_gen)`.
- 5.13: `CREATE EXTENSION btree_gist`; `document_versions_no_overlap` EXCLUDE (`tenant_id WITH =, doc_id WITH =, valid_range WITH &&`) WHERE `upper_inf(system_range)` AND status NOT IN (`ingesting`,`quarantined`,`erased`); unique `document_versions_idem (tenant_id, doc_id, version_key, bronze_sha256)` WHERE `upper_inf(system_range)`; same-shape constraint on chunks per `(tenant_id, document_id, section_path, chunk_index, kind, embed_gen)`; chunk identity unique on `(tenant_id, document_id, section_path, chunk_index, chunk_hash, valid_from, embed_gen)`.
- Composite FKs begin with `tenant_id`.
- `0001` still creates the v2 tables; no v2 code that reads them remains on master. If a v2 table collides with a v3 name, rename it in the same revision and say so in the PR (ASSUMPTION; the arch does not list a v2 teardown).

Out of scope: roles, grants, `ENABLE/FORCE RLS` and policies (E1-T3); seed data other than generation 1; erasure function (E7-T22); partitions.

## Acceptance criteria
- [ ] Given an empty pgvector 0.8 PG17 container, when `python -m src.entrypoint jobs migrate` runs, then it exits 0, `alembic_version` is the new head, and all 5.3 tables exist: `backend/tests/integration/test_v3_schema.py::test_all_tables_exist` (fails before the revisions).
- [ ] Given a fresh migrated DB, then `chunks.embedding` has type `halfvec(1024)`, and `pg_indexes` shows an HNSW index with `m=16, ef_construction=64` and a GIN index on `tsv`: `test_v3_schema.py::test_hnsw_and_gin_indexes`.
- [ ] Given two active `document_versions` rows for one `(tenant_id, doc_id)` with overlapping `valid_range`, when inserted, then the second raises an exclusion violation; identical `(doc_id, version_key, bronze_sha256)` twice raises unique violation; A-B-A text inserts two chunk rows: `test_v3_schema.py::test_bitemporal_constraints`.
- [ ] Given a composite-FK table, when a child row names a parent of another `tenant_id`, then the insert fails: `test_v3_schema.py::test_fk_starts_with_tenant_id`.
- [ ] Given head, when `alembic downgrade 0001` then `upgrade head` runs, then both exit 0 (`test_v3_schema.py::test_migration_roundtrip`).
