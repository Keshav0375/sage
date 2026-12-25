---
key: "E4-T7"
title: "Worker outbox relay (SKIP LOCKED) and the D28 contract"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T3"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#64-outbox-event-contract-d28-kafka-is-a-later-lane-adr-046", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#58-config-keys-names-proposed", "deep-dive/09-observability.md#94-alarms-and-slos", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":400,"id":7043479385,"node_id":"I_kwDOSfd6OM8AAAABo9L3WQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/400"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
The `worker` container polls the `outbox` with `FOR UPDATE SKIP LOCKED` and writes ordered, idempotent, schema-valid event batches to S3 `events/dt=<date>/`.

## Description
Why: D28 outbox contract: "UUIDv7 `event_id` (idempotency key); order by `(aggregate_id, aggregate_seq)`; at-least-once; JSON-Schema per event type in `schemas/events/`; no text payloads; partition key `tenant_id:aggregate_id`; the relay reads only rows with `xmin < pg_snapshot_xmin(pg_current_snapshot())` so commit-order gaps cannot reorder (cost: lag up to the longest open tx)" (05 5.6, 06 6.4). "No Kafka runtime, Schema Registry or topic catalogue in v3."

Build in `backend/src/worker/relay.py`:
1. `schemas/events/IngestPublished.v1.json` (and one schema per event type the code emits, e.g. `ErasureCompleted.v1.json`): ids and hashes only; a CI test validates every outbox insert path against its schema.
2. Relay loop every `OUTBOX_POLL_MS` (default 1000, ASSUMPTION: the arch says "to set"): select unpublished rows `WHERE published_at IS NULL AND xmin < pg_snapshot_xmin(pg_current_snapshot()) ORDER BY aggregate_id, aggregate_seq FOR UPDATE SKIP LOCKED LIMIT n`, validate against the JSON Schema, write a batch object to `events/dt=<date>/` (batch of rows, partition key `tenant_id:aggregate_id` per record, `event_id` in each record), then set `published_at`. A crash between write and update republishes (at-least-once); consumers dedupe on `event_id`.
3. Emit metric `outbox_oldest_age_s` (E8 wires the alarm `fa-outbox-lag`, > 300 s for 10 min).
4. Runs as `fa_worker`; two relays at once never take the same row.

Out of scope: Kafka producer, Schema Registry, the alarm itself, reconciliation.

## Acceptance criteria
- [ ] Given 100 rows over 5 aggregates inserted out of order, when the relay runs, then per aggregate the delivered `aggregate_seq` is strictly increasing (`backend/tests/integration/test_outbox_relay.py::test_order_per_aggregate`).
- [ ] Given a crash after the S3 write and before `published_at`, when the relay restarts, then rows are written again with the same `event_id`s (at-least-once, no new ids) (`test_outbox_relay.py::test_at_least_once`).
- [ ] Given an open transaction holding an earlier row, when the relay polls, then rows committed after it are not delivered until it commits, and order is never inverted (`test_outbox_relay.py::test_open_tx_delays_never_reorders`).
- [ ] Given two relay processes, then no `event_id` is claimed by both in one cycle (`test_outbox_relay.py::test_skip_locked_two_relays`).
- [ ] Given a payload with a text field not in the schema, then validation fails and the row is not published (`backend/tests/test_event_schemas.py::test_no_text_payload`).
