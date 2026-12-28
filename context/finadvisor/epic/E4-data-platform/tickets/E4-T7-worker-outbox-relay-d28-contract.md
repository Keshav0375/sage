---
key: "E4-T7"
title: "Worker outbox relay (SKIP LOCKED) and the D28 contract"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T3", "E2-T11", "E2-T10"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#64-outbox-event-contract-d28-kafka-is-a-later-lane-adr-046", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#58-config-keys-names-proposed", "deep-dive/09-observability.md#94-alarms-and-slos", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: {"repo":"Keshav0375/FinAdvisor","number":400,"id":7043479385,"node_id":"I_kwDOSfd6OM8AAAABo9L3WQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/400"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `worker` container relays the `outbox` as ordered, idempotent, schema-valid event batches to S3 `events/dt=<date>/`, purges Valkey for `cache.purge` rows and marks dead turns interrupted.

## Description
Why: D28 outbox contract: "UUIDv7 `event_id` (idempotency key); order by `(aggregate_id, aggregate_seq)`; at-least-once; JSON-Schema per event type in `schemas/events/`; no text payloads; partition key `tenant_id:aggregate_id`; the relay reads only rows with `xmin < pg_snapshot_xmin(pg_current_snapshot())` so commit-order gaps cannot reorder (cost: lag up to the longest open tx)" (05 5.6, 06 6.4). "No Kafka runtime, Schema Registry or topic catalogue in v3." And: "the `worker` is its own service in prod (a container in the one task in the demo) and only one worker relays at a time (advisory lock)" (05 5.6). The relay makes no model call.

The worker handles one tenant at a time: it lists the tenant ids, then opens one short transaction per tenant with `app.tenant_id` set. Migration 0003 lets `fa_worker` see only the current and the `public` row of `tenants`, so this ticket's migration adds a SELECT policy on `tenants` for `fa_worker` to list ids (ASSUMPTION; column grants stay as they are).

Build in `backend/src/worker/relay.py`:
1. `schemas/events/IngestPublished.v1.json` (and one schema per event type the code emits, e.g. `ErasureCompleted.v1.json`): ids and hashes only; a CI test validates every outbox insert path against its schema.
2. Relay loop every `OUTBOX_POLL_MS` (default 1000, ASSUMPTION: the arch says "to set"): take the relay advisory lock (a worker without it skips the cycle), then per tenant select unpublished rows `WHERE published_at IS NULL AND xmin < pg_snapshot_xmin(pg_current_snapshot()) ORDER BY aggregate_id, aggregate_seq FOR UPDATE SKIP LOCKED LIMIT n`, validate against the JSON Schema, write a batch object to `events/dt=<date>/` (partition key `tenant_id:aggregate_id` per record, `event_id` in each record), then set `published_at`. A crash between write and update republishes (at-least-once); consumers dedupe on `event_id`.
3. Emit metric `outbox_oldest_age_s` (E8 wires the alarm `fa-outbox-lag`, > 300 s for 10 min).
4. Runs as `fa_worker`.
5. `cache.purge` rows (schema `schemas/events/cache.purge.v1.json`, ids only; own aggregate, so they delay no other event). The worker deletes `fa:ac:{tenant}:*` and `fa:turn:{tenant}:*` by SCAN (all tenants for a public document), with the Valkey client of E2-T10 (`VALKEY_URL`). It deletes at once and again when the row is 2 min old, then scans again and sets `published_at` only when no key is left (05-1 5.15). After a crash or a Valkey error the row stays open and the delete runs again. ASSUMPTION: a `cache.purge` row is not written to `events/`.
6. Dead turns: a `turn_events` seq 0 row older than 5 min whose `data.status` is still `running` gets `data.status = interrupted` (07 7.0). The api sets `done` or `failed`. The money side is E2-T13: this job touches no budget table.
7. Migration: grant `fa_worker` SELECT and UPDATE on `turn_events`, with a policy that matches the tenant only, not `app.user_id`. Update `backend/tests/integration/test_rls_roles.py`.

8. Start command `python -m src.entrypoint worker`, owned by this ticket. In `backend/src/entrypoint.py` add the `worker` subcommand next to `api` and `jobs` (the usage metavar becomes `{api,worker,jobs}`); it runs the relay loop of `backend/src/worker/relay.py` until SIGTERM, then finishes the current cycle and exits 0. Update the entrypoint comment in `backend/Dockerfile`. In ECS, on the image ENTRYPOINT `python -m src.entrypoint`, the container `command` is `["worker"]`.

Out of scope: Kafka producer, Schema Registry, the alarm itself, reconciliation. Live run: none (tests of this ticket)

## Tests
- Unit: `backend/tests/test_event_schemas.py`
- Integration: `backend/tests/integration/test_outbox_relay.py`, `backend/tests/integration/test_worker_entrypoint.py`, `backend/tests/integration/test_rls_roles.py` (real Postgres and Valkey containers; moto S3)

## Acceptance criteria
- [ ] Given 100 rows over 5 aggregates inserted out of order, when the relay runs, then per aggregate the delivered `aggregate_seq` is strictly increasing (`backend/tests/integration/test_outbox_relay.py::test_order_per_aggregate`).
- [ ] Given a crash after the S3 write and before `published_at`, when the relay restarts, then rows are written again with the same `event_id`s (at-least-once, no new ids) (`test_outbox_relay.py::test_at_least_once`).
- [ ] Given an open transaction holding an earlier row, when the relay polls, then rows committed after it are not delivered until it commits, and order is never inverted (`test_outbox_relay.py::test_open_tx_delays_never_reorders`).
- [ ] Given two worker processes, then only the advisory lock holder relays in a cycle and no `event_id` is delivered by both (`test_outbox_relay.py::test_one_relay_at_a_time`).
- [ ] Given a `cache.purge` row and keys for that tenant (and, for a public document, all tenants), then they are deleted at once and again at 2 min, and `published_at` stays null until a final scan finds no key; with Valkey down the row stays open and is retried (`backend/tests/integration/test_outbox_relay.py::test_cache_purge`, compose Valkey).
- [ ] Given seq 0 rows `running` for 6 min, `running` for 1 min and `done` for 6 min, then only the first becomes `interrupted`, for two users and two tenants, and no budget row changes (`backend/tests/integration/test_outbox_relay.py::test_dead_turns_interrupted`).
- [ ] Given a payload with a text field not in the schema, then validation fails and the row is not published (`backend/tests/test_event_schemas.py::test_no_text_payload`).
- [ ] Given a migrated test database with one unpublished `outbox` row, when `python -m src.entrypoint worker` runs as a subprocess, then the row gets `published_at`, and after SIGTERM the process exits 0 within 30 s (ASSUMPTION) (`backend/tests/integration/test_worker_entrypoint.py::test_worker_starts_and_stops`).
- [ ] Given the new migration, then grants and policies on a migrated database equal the updated expected lists (`backend/tests/integration/test_rls_roles.py::test_grants_are_exact`, `::test_policies_are_exactly_the_expected_ones`).
