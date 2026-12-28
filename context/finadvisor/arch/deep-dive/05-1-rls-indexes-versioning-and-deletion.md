> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
### 5.11 Row-level security

Rewrite for v3 (D13, ADR-049; amended by D29-D40 of [decision-v3.1](../../library/research/r5/decision-v3.1.md), ADR-054 to ADR-057) of the v2 RLS, partition, versioning and deletion sections. Tables and roles are in [05](05-data-model-and-storage.md). v2 (GCP, 16 roles, LIST partitions per tenant, Kafka and BigQuery deletion windows) is superseded; evidence for the pattern stays PostgreSQL RLS docs https://www.postgresql.org/docs/17/ddl-rowsecurity.html and AWS multi-tenant pgvector https://aws.amazon.com/blogs/database/self-managed-multi-tenant-vector-search-with-amazon-aurora-postgresql/ .

Rules:
- Every table: `ENABLE` and `FORCE ROW LEVEL SECURITY`. Four roles: `fa_owner` (migrations), `fa_app`, `fa_worker`, `fa_eval` (read-only except spend rows, 5.4).
- Settings are transaction-local, set by the principal middleware after the JWT verifies (D21): `set_config('app.tenant_id', $1, true)`, `app.user_id`, `app.role`, `app.tier`, `app.jurisdictions` with bind parameters. Policies call `current_setting('app.x')` without `missing_ok`, so an unset value raises (fail closed). Pooled connections never carry a setting across transactions (tx-local).
- SELECT is own tenant OR `public`; INSERT/UPDATE/DELETE never reaches `public` from `fa_app`. `<PUBLIC>` is the uuid literal substituted by the migration, so a request cannot change it.

```sql
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;  ALTER TABLE chunks FORCE ROW LEVEL SECURITY;

CREATE POLICY chunks_select_app ON chunks FOR SELECT TO fa_app
  USING ( (tenant_id = current_setting('app.tenant_id')::uuid OR tenant_id = '<PUBLIC>'::uuid)
          AND tier_required <= current_setting('app.tier')::int
          AND jurisdiction = ANY (string_to_array(current_setting('app.jurisdictions'), ',')) );

CREATE POLICY chunks_worker ON chunks FOR ALL TO fa_worker
  USING      ( tenant_id = current_setting('app.tenant_id')::uuid )
  WITH CHECK ( tenant_id = current_setting('app.tenant_id')::uuid );
```

`documents` and `document_versions` follow the same shape (`document_versions` also requires a visible `documents` row). Subject tables (`conversations`, `messages`, `turn_events`, `feedback`): tenant match AND `user_id = app.user_id`; `fa_worker` matches tenant only on `messages` and `turn_events`, for SELECT, UPDATE and DELETE (online eval, dead turns, retention). The worker handles one tenant at a time: it lists the tenant ids, then opens one short transaction per tenant with `app.tenant_id` set. `users`: own row, or all rows of the tenant when `app.role = 'admin'`; the policy allows UPDATE only by admin, but no role has an UPDATE grant on `users` today (`migrations/versions/0003_roles_rls.py` `_GRANTS`; section 5.4 agrees), `tenant_id` immutable (no self-escalation). The policy `users_lookup` (0004) also lets `fa_app` SELECT the own-tenant row whose `idp_sub` equals `app.idp_sub`, for the principal lookup; an unset or empty value gives no row. `tenant_budget`, `budget_reservation` (grants in [5.4](05-data-model-and-storage.md#54-roles-d13)), `answer_cache` (until E2-T10), `outbox`, `ingest_jobs`, `quarantine_items`, `erasure_*`, `eval_scores`: tenant match for the roles that hold grants. `llm_ledger` has no tenant policy (5.4). `fa_eval` policies equal `fa_app`'s pinned to the `eval` tenant plus `public` reads. ASSUMPTION: `fa_worker` may write the `public` tenant when `app.tenant_id` is the public uuid (no separate public-writer role in D13); the ingest run-task is operator-run and not user-facing. Tables without `tenant_id` also have RLS, with a policy only for the roles that hold a grant. TEMPORARY is revoked from PUBLIC (a temporary table would shadow a real one in a pooled session).

RLS is isolation, not time: a forgotten `as_of` predicate gives a stale answer, not a leak. A CI test requires `valid_range @>` in every SQL string of the retrieval module, and the verifier re-checks validity after generation ([12.5](12-ai-system.md#125-verifiers-bound-to-model-written-quotes)).

Leak matrix (runs on the pgvector service container in PR CI and on the `env` target): cross-tenant read, cross-tenant insert, update into `public`, delete in `public`, FK existence probes, tier and jurisdiction filters, advisor self-escalation, pooled-connection reuse, wrong-cell token returns 421 and the tenant lookup is the only query, honeytoken of firm A never appears in an answer for firm B.

### 5.12 Vector index, FTS and the hybrid statement (D12)

Single table `chunks`, no partitions (deferred; 2.5k chunks; trigger: HNSW build or p95 miss near 100k chunks, to measure, or a recall or p95 miss for any tenant, [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)). Indexes:
- HNSW on `embedding halfvec_cosine_ops`, `m = 16`, `ef_construction = 64`, partial `WHERE kind = 'child' AND embed_gen = <n>` (one index per embedding generation).
- GIN on `tsv` (`to_tsvector('simple', section_path || ' ' || content)`, generated stored).
- btree `(tenant_id, document_id)`, `(tenant_id, parent_id)`, `(tenant_id, tier_required, jurisdiction)`, `(tenant_id, chunk_hash, embed_gen)` (vector reuse), GiST on `valid_range` from the EXCLUDE constraint (5.13).
- Query-time, per transaction (`SET LOCAL`): GUC `hnsw.ef_search = 40`; `SET LOCAL hnsw.iterative_scan = relaxed_order`, so that RLS filtering after the ANN scan does not starve a small tenant (pgvector 0.8; flags UNCONFIRMED in evidence, https://github.com/pgvector/pgvector ). With superseded rows present, iterative scan gives no full-recall guarantee: measure recall@10 and p95 on a build with ~30% superseded rows before the partial `WHERE upper_inf(system_range)` index is adopted (spike, to measure).
- `ts_rank` is not BM25; pg_textsearch availability on RDS PG17 is not confirmed, so FTS stays `ts_rank` (to measure against the ladder arm A1).

One statement, RLS applied to both legs, RRF `k = 60`, as_of and active generation in both legs (stage 6 of [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)):

```sql
WITH dense AS (
  SELECT id, parent_id, row_number() OVER (ORDER BY embedding <=> $1::halfvec) AS r
  FROM chunks WHERE kind = 'child' AND embed_gen = <G>
    AND valid_range @> $5::date AND upper_inf(system_range)
  ORDER BY embedding <=> $1::halfvec LIMIT $2),
fts AS (
  SELECT id, parent_id, row_number() OVER (ORDER BY ts_rank(tsv, q) DESC) AS r
  FROM chunks, websearch_to_tsquery('simple', $3) q
  WHERE kind = 'child' AND tsv @@ q AND embed_gen = <G>
    AND valid_range @> $5::date AND upper_inf(system_range)
  ORDER BY ts_rank(tsv, q) DESC LIMIT $2)
SELECT id, parent_id, sum(1.0 / (60 + r)) AS rrf
FROM (SELECT * FROM dense UNION ALL SELECT * FROM fts) u
GROUP BY id, parent_id ORDER BY rrf DESC LIMIT $4;   -- $4 = 30 candidates
```

`$5` is `as_of` from the resolver (date in the question, else the UI chip, else DB `current_date`), never from the model. `<G>` is the active generation read from `tenants.active_embed_gen`, so a half-built generation is invisible. It is inlined as an integer literal (cast from the DB value, never user input), not a bind parameter: a generic prepared plan cannot match the partial HNSW index predicate `WHERE embed_gen = <n>`, so a bind `$6` would silently fall back to a scan (alternative, not chosen: `plan_cache_mode = force_custom_plan`). Statement timeout 400 ms; on timeout the FTS leg alone runs. Config keys: `RRF_K` (60), `HNSW_EF_SEARCH` (40), `RETRIEVAL_TIMEOUT_MS` (400), `RETRIEVAL_LEG_LIMIT` (30), `RETRIEVAL_CANDIDATE_LIMIT` (30). The rerank takes only the first `RERANK_CANDIDATES=15` of them ([12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)). When the query embedding is missing, the FTS leg searches with OR words, not all words. A result takes its parent's text; a parent not valid at `as_of` falls back to the child's text. Index builds: `maintenance_work_mem` is bounded by 1 GB RAM on `db.t4g.micro`; fine at 2.5k chunks.

### 5.13 Bitemporal versioning

Valid time = when the text was in force (eCFR amendment date, CELEX date, legislation point-in-time date, filing date); system time = when we learned it. `document_versions` and `chunks` carry `valid_range daterange` (half-open, UTC days) and `system_range tstzrange`; `as_of` is a hard filter on `valid_range` and `upper_inf(system_range)` (current belief). Evidence: as-of retrieval, arXiv 2608.09393 (r5-Q2); PostgreSQL range types https://www.postgresql.org/docs/17/rangetypes.html .

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE document_versions ADD CONSTRAINT document_versions_no_overlap
  EXCLUDE USING gist (tenant_id WITH =, doc_id WITH =, valid_range WITH &&)
  WHERE (upper_inf(system_range) AND status NOT IN ('ingesting','quarantined','erased'));
CREATE UNIQUE INDEX document_versions_idem ON document_versions
  (tenant_id, doc_id, version_key, bronze_sha256) WHERE upper_inf(system_range);
-- chunks: same shape per (tenant_id, document_id, section_path, chunk_index, kind, embed_gen)
```

- Range merge at publish: for each section path, the same `chunk_hash` as the previous version extends `valid_range` (no embed call); a changed chunk closes the old row and inserts a new one; a removed section closes the row. Embeds scale with changed sections, not versions x sections.
- Chunk identity unique on `(tenant_id, document_id, section_path, chunk_index, kind, chunk_hash, lower(valid_range), embed_gen)` `NULLS NOT DISTINCT`, partial `WHERE upper_inf(system_range)`; `lower(valid_range)` makes an A-B-A text two disjoint rows.
- Same `version_key` with different bytes is a silent edit: close the old `system_range`, insert a new row with the same `valid_range`, log an event.
- Publish transaction order: close old rows, insert new rows, flip status, bump `tenants.corpus_epoch` last (cache keys change with it).
- Constraint checks bypass RLS; all keys start with `tenant_id`, so they leak nothing across tenants. PostgreSQL 17 can declare EXCLUDE on partitioned tables, so deferring partitions costs nothing later.
- Subject data (`conversations`, `messages`, `feedback`) is not bitemporal: plain rows, so erasure stays physical.

### 5.14 Embedding generations

`embedding_generations(gen, model_id, dim, status in building/validating/active/retired)` is global reference data written by migrations or by `owner_sql` (run as `fa_owner`; the insert lifts and restores FORCE RLS in one transaction); `tenants.active_embed_gen` names the generation queries use. A new generation is a second set of `chunks` rows with the new `embed_gen` beside the old one, its own partial HNSW index, invisible to queries (the hybrid statement filters on the inlined `<G>`). `jobs schema-check` leaves out these per-generation HNSW indexes. Flow: build, validate (ladder rerun, recall@10 within 2 points, [13.6](13-evaluation-and-llmops.md#136-release-gate)), flip the pointer in one transaction, keep the old generation for rollback, retire it after verification (`retire` changes the status only and deletes no row). The public tenant flips first. `retire` sees only the own and the public tenant, so the operator checks all tenants. As a build check, `activate` refuses only a tenant with nothing built in the new generation; a partial build passes. `rollback` has no order guard. A fresh env never needs a migration: blue/green is exercised only by the `reindex-drill` workflow (generation 2, flip, rollback test). Embedding cache `sha256(chunk)+model+dim` makes unchanged chunks free. The model is `text-embedding-3-small` with `dimensions=1024` (D35, ADR-056), so `halfvec(1024)` and the HNSW index are unchanged. The change to this model is a new embedding generation: vectors of two models never mix.

### 5.15 Erasure, lighter variant (D13, D14, ADR-047)

Scope (v3): a demo-grade, provable deletion for a document or source subject; no signed receipts, no canary drill, no cross-system attestation (all deferred, ADR-047). Lands in phase 4.

1. `erasure_ledger` row first (append-only, salted hash of `doc_key` and `sha256`, no content; the salt is the secret `ERASURE_HASH_SALT`); a write guard in the ingest path reads it uncached so erased bytes are not re-ingested. Then, **before** any erasing, write a tombstone (hashes and ids only) to `erasure/tombstones/` in the persist bucket of the same account (versioned; it stays when an environment is destroyed).
2. `erase_subject(tenant_id, doc_key)` (the one `SECURITY DEFINER` function, owned by `fa_owner`, `search_path` fixed, EXECUTE to `fa_worker`): deletes `chunks`, `document_versions`, `documents`, `quarantine_items`; `VACUUM` of the touched tables. Until E2-T10 it also deletes `answer_cache` rows by `source_document_ids`. After it, erasure writes a `cache.purge` outbox row and the worker purges Valkey twice ([4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058)). After the second delete the worker scans again and sets `published_at` only when no key is left.
3. S3: delete `bronze/`, `silver/`, `quarantine/` objects for the subject including all object versions and delete markers; rewrite the `events/` Parquet partitions without the subject and rebuild gold (no Iceberg, no time travel).
4. Probe: wait until the `cache.purge` row has `published_at` (this is the Valkey check; the proof job never connects to Valkey); Postgres rows = 0 for each table; no S3 key (current or version) contains the id; Athena `corpus_stats` shows 0 for the subject; write one `erasure_proof` row with the per-store results.
5. Bootstrap persist bucket: the bronze cache and embedding cache entries for the subject are deleted too (otherwise a rebuild would resurrect it); this is a done-check, not an extra store.
6. Not claimed: provider-side retention (OpenAI; terms UNCONFIRMED), Langfuse Cloud traces (traces hold ids and hashes only; best-effort trace delete by id is OPEN, see section 6), and Postgres backups. Demo: retention 0, none exist. Prod: erased data can live in backups for up to 14 days; tell customers.
7. **After a restore (prod, ADR-065):** replay the tombstones newer than the restore point. `/readyz` stays red until the replay is done.

Superseded (v2, GCP): per-store deletion windows for Cloud SQL backups (7 d), GCS soft delete, BigQuery time travel 48 h + fail-safe 7 d, Kafka retention, HMAC receipts with a KMS key, daily ledger export, `erasure-replay` after restore, hourly tombstone sweeps. v3 has no Kafka, and its backup and replay rules are steps 6 and 7 above; ADR-029 and ADR-030 are replaced by ADR-047.

### 5.16 Failure modes and done-checks

| Failure | Behaviour |
|---|---|
| `app.tenant_id` unset | policy raises; request fails closed (500, no data) |
| EXCLUDE violation at publish | tx rolls back, version stays `ingesting`, job `failed` |
| Erasure interrupted after the ledger row | rerun is idempotent; ledger blocks re-ingest; proof row written only when all probes pass |
| Active generation half-built | queries use the old pointer; flip refused unless status `validating` passed |
| Database restored from backup (prod) | `/readyz` red until the newer S3 tombstones are replayed |
| Iterative scan misses recall with superseded rows | partial index on current rows (trigger recorded above) |

Done-checks: leak matrix passes (all cases above); `valid_range @>` present in every retrieval SQL (static test); overlapping version insert is rejected; A-B-A text gives two rows; identical bytes twice give one row; `reindex-drill` flips and rolls back with no query downtime; erasure probe returns 0 rows everywhere and no S3 key holds the id, including the bootstrap caches; the tombstone exists in S3 before any row is erased; a restore followed by replay leaves 0 rows for the subject; startup refuses with a BYPASSRLS or owner role.
