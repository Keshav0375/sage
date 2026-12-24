# FinAdvisor v3 schema (for E1-T3: roles, grants, ENABLE/FORCE RLS, policies)
Revision `0002`, down_revision `0001`. `backend/migrations/versions/0002_v3_schema.py` at `33f02a7024fdbbb323b8dbe7f36f64bfac2454b9`. 0002 adds no roles, grants or RLS.

## v3 tables (19). Tenant tables have `tenant_id uuid NOT NULL REFERENCES tenants (id)`
- users: tenant_id, id, idp_sub, role, tier, jurisdictions
- documents: tenant_id, id, doc_key, source_id, title, doc_type, jurisdiction, tier_required, licence_class, source_class, status
- document_versions: tenant_id, version_id, doc_id, version_key, valid_range, system_range, bronze_sha256, parser_version, attribution_text, scan_passed, status
- chunks: tenant_id, id, document_id, version_first_id, version_last_id, parent_id, kind, chunk_index, section_path, content, context_prefix, chunk_hash, valid_range, system_range, embed_gen, embedding halfvec(1024), tsv (generated), tier_required, jurisdiction
- conversations: tenant_id, id, user_id, title, created_at, updated_at
- messages: tenant_id, id, conversation_id, turn_id, role, content, status, model, prompt_version, citations, retrieval_chunk_ids, retrieval_degraded, usage, refusal_code
- turn_events: tenant_id, turn_id, seq, user_id, event, data, request_hash, expires_at
- answer_cache (UNLOGGED): tenant_id, cache_key, answer, citations, source_document_ids, expires_at
- ingest_jobs: tenant_id, id, source_id, connector, state, attempts, claimed_at
- outbox: tenant_id, id, aggregate_id, aggregate_seq, event_type, schema_version, payload, created_at, published_at
- quarantine_items: tenant_id, id, document_id (nullable), bronze_sha256, stage, rule, detail
- erasure_ledger: tenant_id, doc_key_hash, sha256, request_id, requested_at
- erasure_proof: tenant_id, request_id, stores_checked, rows_removed, s3_probe_result, proved_at
- eval_scores: tenant_id, id, message_id, judge_model, metric, score, created_at
- feedback: tenant_id, id, message_id, user_id, score, comment

## No tenant_id (4)
- tenants (tenant key is `id`): id, slug, kind ('firm','public','eval'), home_cell, corpus_epoch, acl_version, active_embed_gen, llm_egress_ack
- embedding_generations (global, written by migrations only): gen, model_id, dim, status; seeded (1,'voyage-4',1024,'active')
- llm_ledger: id, ts, provider, model, tokens_in, tokens_out, cost_usd, request_id
- langfuse_usage: month, units

## v2 tables (from 0001)
- Renamed: documents -> v2_documents, chunks -> v2_chunks (pkeys v2_documents_pkey, v2_chunks_pkey). The names documents/chunks are now NEW tables.
- Left as is: suitability_rules.
- Carried over from 0001: v2_chunks keeps ENABLE + FORCE RLS and policy `chunk_visibility` (FOR SELECT; settings app.user_tier, app.user_jurisdictions). Roles `finadvisor_app` (SELECT) and `finadvisor_service` (ALL), with grants on v2_documents, v2_chunks, suitability_rules. Downgrade of 0001 does not drop the roles (cluster-global), so create roles guarded.

## Keys, constraints, indexes
- PKs: (tenant_id, id) on users, documents, chunks, conversations, messages, ingest_jobs, outbox, quarantine_items, eval_scores, feedback; document_versions (tenant_id, version_id); turn_events (tenant_id, turn_id, seq); answer_cache (tenant_id, cache_key); erasure_ledger (tenant_id, doc_key_hash, sha256); erasure_proof (tenant_id, request_id); tenants (id); embedding_generations (gen); llm_ledger (id); langfuse_usage (month)
- Uniques (unnamed): tenants (slug); users (tenant_id, idp_sub); documents (tenant_id, doc_key)
- Unique indexes: `document_versions_idem`, `chunks_identity` (both partial on upper_inf(system_range))
- EXCLUDE: `document_versions_no_overlap`, `chunks_no_overlap` (gist)
- CHECK (named): `chunks_embedding_child_only`
- Composite FKs, named `<table>_tenant_id_<column>_fkey`: document_versions.doc_id->documents; chunks.document_id->documents; chunks.version_first_id, version_last_id->document_versions; chunks.parent_id->chunks; conversations.user_id->users; messages.conversation_id->conversations; turn_events.user_id->users; quarantine_items.document_id->documents; eval_scores.message_id->messages; feedback.message_id->messages; feedback.user_id->users
- Other FKs: tenants.active_embed_gen, chunks.embed_gen -> embedding_generations(gen). No FK turn_events->messages.
- HNSW `chunks_embedding_gen1_hnsw` (halfvec_cosine_ops, partial: kind='child' AND embed_gen=1); GIN `chunks_tsv_gin`
- btree: `chunks_document_idx`, `chunks_parent_idx`, `chunks_access_idx` (tenant_id, tier_required, jurisdiction), `chunks_hash_idx`
- Extensions: btree_gist (0002); vector, pgcrypto (0001). UNLOGGED: answer_cache only.

## Test helpers (paths under backend/; T = tests/integration/test_v3_schema.py, M = tests/test_migrations.py)
- T:366 `database` (migrated throwaway db name); T:374 `conn` (asyncpg, connects as the DB_USER admin)
- T:416 `_row(table, ids)` valid row (not for tenants, embedding_generations, answer_cache, ingest_jobs, outbox, erasure_*, llm_ledger, langfuse_usage); T:505 `_seed_tenant(conn, slug, same_ids)` tenant + user, document, version, chunk, conversation, message
- T:383 `_insert`; T:389 `_rejects(conn, error, constraint, table, row)`; T:531 `_execute(database, sql)`
- T:33 `COLUMNS`, T:245 `GLOBAL_TABLES`, T:244 `V2_TABLES`: drive per-table RLS assertions from these
- M:80 `new_database` (create/drop factory); M:41 `pg_tools` (psql, pg_dump); M:47 `_admin_url`; M:134 `_migrate`; M:140 `_alembic`; M:146 `_dump` (--no-owner --no-privileges: ignores grants); M:74 `_scalars_sync`
- tests/conftest.py:143 `postgres_available`; :186 `integration_schema` (migrates the shared db); :205 `async_engine`
- M:35 `HEAD = "0002"`: bump for a new revision, also tests/docker/check_image.sh:137

## Test database
`make test-integration` (repo root): docker compose postgres (pgvector/pgvector:0.8.5-pg17), kafka, migrate; env file .env.integration.
Env names: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, REQUIRE_SERVICES, ENV_FILE, INTEGRATION_PROJECT, POSTGRES_HOST_PORT, KAFKA_HOST_PORT, KAFKA_BOOTSTRAP.
