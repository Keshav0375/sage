---
key: "E4"
title: "Data platform"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/06-interfaces-and-contracts.md#64-outbox-event-contract-d28-kafka-is-a-later-lane-adr-046", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "decision-logs.md#adr-047-erasure-lighter-variant", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":357,"id":7043431616,"node_id":"I_kwDOSfd6OM8AAAABo9I8wA","url":"https://github.com/Keshav0375/FinAdvisor/issues/357"}
updated: "2026-12-26"
---
## Goal
Lane L-DATA: the public-corpus ingest pipeline and its warehouse. Connectors S2 (eCFR Part 275, committed file), S3 (EUR-Lex), S4 (legislation.gov.uk) and S1 (SEC 497K sample) feed S3 `bronze/` (sha256, immutable), `silver/` Parquet and `quarantine/`; an `ingest` run-task (embeddings through its Kong sidecar with its own OpenAI project key; job lease, 3 attempts) writes chunks, an `ingest_jobs` row and an `outbox` row in one transaction; the `worker` relay (one at a time, `FOR UPDATE SKIP LOCKED`) publishes the D28 contract to `events/`, purges Valkey for `cache.purge` rows and marks dead turns interrupted; Athena + Glue + dbt-athena build the gold models; `erase_subject()` with a tombstone in S3 and an `erasure_proof` row prove deletion; for prod, erasures are replayed after a restore and old rows are deleted; three synthetic firms overlay the public documents.

## Scope
Tickets (see plan.md section 3):
- E4-T1 spike S-D1 (Athena + dbt-athena, plain-Parquet erasure probe)
- E4-T2 S2 connector, chunking, `ingest_jobs` run-task (skeleton)
- E4-T3 connector protocol, HTTP fetch base, bronze and silver layers
- E4-T4 S3 EUR-Lex connector
- E4-T5 S4 legislation.gov.uk connector
- E4-T6 S1 SEC 497K connector
- E4-T7 worker outbox relay and the D28 contract
- E4-T8 quarantine and Pandera silver validation
- E4-T9 Athena/Glue + dbt-athena gold models
- E4-T10 erasure ledger, proof and drill
- E4-T11 three synthetic firms overlay
- E4-T12 replay erasures from S3 after a database restore (prod)
- E4-T13 delete old messages and published outbox rows in batches (prod)

Out of scope: schema, RLS and migrations (E1-T2, T3); embed client and cache (E1-T5, E2-T11); embedding generations (E1-T10); ingest scan rules (E6-T5); Kafka runtime, reconciliation job, quarantine UI, signed receipts, Iceberg (plan.md section 8); Terraform for buckets, Glue and the Athena workgroup (E7).

## ADRs
ADR-046 (data platform: outbox, S3 layers, Athena, dbt), ADR-047 (erasure, lighter variant). D10, D11, D14, D28 in decision-v3. ADR-058 (Valkey), ADR-065 (recovery and erasure replay), ADR-067 (OpenAI project for ingest) from v3.2.

## Exit criteria
- Phase 1: S2 ingest yields chunks <= 512 tokens, embeddings in the active generation (`text-embedding-3-small`), 0 quarantine on clean input; identical bytes twice write no new rows and embed nothing (05 5.10).
- Phase 2: S3, S4, S1 ingest; target about 2,000-2,600 chunks for S1-S4 together, sizes recorded; injected fixture gives 1 quarantine row.
- Phase 4: outbox relay test (at-least-once, order per aggregate, an open transaction delays but never reorders); gold models build under the 1 GB Athena scan cap; erasure probe: 0 rows in every store and no S3 key (current or version, bootstrap caches included) holds the id; the tombstone is written before erasing and the `cache.purge` row is published with no Valkey key left.
- Prod (not needed for the demo): E4-T12 and E4-T13 tests pass.
- Spike S-D1 result and ADR-046 addendum committed.

## Re-plan 2026-12-20 (pruned master)
- E4-T1: text only; spike script, `docs/spikes/` and `backend/tests/spikes/` are new directories (deleted by E0-T16). No deps or size change. No ticket grew; all other E4 tickets are unchanged (they already build new modules).
