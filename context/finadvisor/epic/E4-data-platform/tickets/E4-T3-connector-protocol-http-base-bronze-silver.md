---
key: "E4-T3"
title: "Connector protocol, HTTP fetch base, bronze sha256 and silver layers"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T2"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":396,"id":7043475586,"node_id":"I_kwDOSfd6OM8AAAABo9Logg","url":"https://github.com/Keshav0375/FinAdvisor/issues/396"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Replace the S2-only code with a Connector Protocol that has exactly two implementations (HTTP fetch, committed-file), and write the bronze (sha256, immutable) and silver (sectioned Parquet) layers.

## Description
Why: "Connector Protocol with exactly 2 implementations (HTTP fetch with a declared User-Agent and throttle; committed-file) ... Methods `list()` and `fetch()`; bytes land in S3 `bronze/` by sha256" (06 6.7) and "`bronze/{tenant_id}/{sha256}`: raw bytes, immutable, content-addressed; identical bytes are a no-op. `silver/tenant_id=<id>/doc_id=<id>/version=<id>/`: sectioned Parquet (section path, text, hashes)" (05 5.5).

Build in `backend/src/ingest/`:
1. `connector.py`: `Connector` Protocol with `list() -> Iterable[DocRef]` and `fetch(ref) -> FetchResult(bytes, content_type, source_meta)`; `CommittedFileConnector` (S2 refactored onto it) and `HttpConnector` (declared `CONNECTOR_USER_AGENT`, throttle `CONNECTOR_MAX_RPS=10`, gzip accepted, retry with backoff on 429/5xx, job `failed` with `attempts` incremented when blocked). No third implementation, no `source_registry`/`source_observations` tables (05 "Not carried").
2. `bronze.py`: `put_bronze(tenant_id, data) -> sha256`; key `bronze/{tenant_id}/{sha256}` in `BRONZE_BUCKET`; existing key is a no-op; also writes through to the bronze cache in `PERSIST_BUCKET`, key `bronze-cache/{tenant_id}/{sha256}` (ASSUMPTION), so a rebuild does not refetch. With `PERSIST_BUCKET` unset, skip the cache (compose, CI).
3. `silver.py`: write sectioned Parquet (section path, text, hashes) at the partitioned key, one file per version; parsers return `Section` rows.

Out of scope: S3/S4/S1 parsers (T4-T6), validation (T8), relay (T7). Live run: E9-T2.

## Tests
- Unit: `backend/tests/ingest/test_bronze.py` (moto S3), `backend/tests/ingest/test_http_connector.py` (fake server, no web call), `backend/tests/ingest/test_silver.py`
- Integration: `backend/tests/integration/test_ingest_s2.py` (real Postgres; stub OpenAI)

## Acceptance criteria
- [ ] Given identical bytes written twice (moto S3), then one object exists and the second call performs no `PutObject` (`backend/tests/ingest/test_bronze.py::test_identical_bytes_noop`).
- [ ] Given an existing bronze key with different bytes under the same sha256 path request, then the write is refused and the object is unchanged (`test_bronze.py::test_immutable`).
- [ ] Given 30 fetches against a fake server with `CONNECTOR_MAX_RPS=10`, then the observed rate never exceeds 10 req/s and every request carries the declared User-Agent (`backend/tests/ingest/test_http_connector.py::test_throttle_and_user_agent`).
- [ ] Given a 429 then 200, then the fetch retries with backoff and succeeds; given persistent 429, then the job is `failed` with `attempts` = limit (`test_http_connector.py::test_retry_and_fail`).
- [ ] Given S2 run through the new protocol, then the T2 integration tests still pass and a silver Parquet file exists with columns section path, text, hash (`backend/tests/integration/test_ingest_s2.py::test_s2_ingest_end_state`, `backend/tests/ingest/test_silver.py::test_schema`).
