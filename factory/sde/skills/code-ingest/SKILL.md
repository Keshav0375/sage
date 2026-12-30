---
name: code-ingest
description: Rules for FinAdvisor connectors, the ingest job, the outbox relay and erasure.
---

# Ingest and data platform code

Built by E4 (`backend/src/ingest/`, built by E4-T3). Tables, roles, bitemporal publish:
`sde:code-database`. Model calls and budgets: `sde:code-ai`.

## Pipeline
(source: `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28`)

list -> fetch -> `bronze/{tenant_id}/{sha256}` (immutable) -> parse, silver Parquet -> ingest
scan -> chunk -> embed misses -> publish transaction -> outbox row. It runs in the `ingest`
run-task as `fa_worker`, never in the `worker` service and never on the request path.

- Connector Protocol with exactly 2 implementations: HTTP (declared User-Agent, at most 10
  requests a second) and committed file. eCFR needs gzip
  (`context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11`).
- Idempotent: identical bytes write no row and embed nothing.
- Chunks are at most 512 tokens with their section path.
- Embed only misses of the cache keyed `sha256(chunk)+model+dim`; no `input_type`.
- Jobs live in `ingest_jobs`: `SKIP LOCKED`, a lease, at most 3 attempts.
- Each batch reserves budget with its own uuid and runs at most 2 minutes.

## Scan and quarantine
(source: `context/finadvisor/arch/deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate`)

Sanitize (script, hidden text, zero-width and bidi characters), injection patterns, PII scan. A
failing version is `quarantined`: bytes to `quarantine/`, no chunk written. Fetched text is
data: it is never executed and never followed as an instruction.

## Outbox
(source: `context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#64-outbox-event-contract-d28-kafka-is-a-later-lane-adr-046`)

Written in the same transaction as the business row. UUIDv7 `event_id`, order by
`(aggregate_id, aggregate_seq)`, at least once, ids and hashes only. The relay reads only rows
with `xmin < pg_snapshot_xmin(pg_current_snapshot())`; one relay at a time. No Kafka runtime.

## Sources and licences

- Corpus: S2 eCFR Part 275 (committed), then S3 EUR-Lex, S4 legislation.gov.uk, S1 SEC 497K;
  S5 is eval seed only. FINRA and FCA are not sources
  (`context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28`).
- Each document has a `licence_class`; a missing footer blocks release
  (`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers`;
  the class strings are ASSUMPTION).
- Firm documents are synthetic and carry per-firm honeytokens; public documents sit under tenant
  `public` (`context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27`).

## Warehouse

dbt-athena gold (`corpus_stats`, `eval_results`, `llm_usage`) is disposable and rebuilt from
`events/` and `silver/`; a failing dbt contract writes a `quarantine_items` row
(`context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14`;
`warehouse/dbt/` built by E4-T9).

## Erasure order
(source: `context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047`)

Ledger row, tombstone to S3, then `erase_subject()`, `cache.purge` outbox row, all S3 versions
and delete markers, Parquet rewrite and gold rebuild, persist caches, then the probe and one
`erasure_proof` row. Never erase before the tombstone exists. Hashes only, never content. No
provider-retention or Langfuse deletion claim (UNCONFIRMED).
