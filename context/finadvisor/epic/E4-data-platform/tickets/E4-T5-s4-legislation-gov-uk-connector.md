---
key: "E4-T5"
title: "S4 legislation.gov.uk connector"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T3"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":398,"id":7043477518,"node_id":"I_kwDOSfd6OM8AAAABo9LwDg","url":"https://github.com/Keshav0375/FinAdvisor/issues/398"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Ingest the S4 UK legislation source over the HTTP fetch connector into tenant `public` with `jurisdiction` UK.

## Description
Why: "Phase 2 adds ... S4 (legislation.gov.uk, script)" (05 5.6, D10). The arch names no exact documents; ASSUMPTION: a small named list (UK financial-services primary and secondary instruments chosen by the builder, recorded in `corpus/s4_legislation/manifest.json`), fetched by the HTTP connector from the legislation.gov.uk XML endpoints.

Build `backend/src/ingest/legislation.py`: parse CLML XML to sections (`section_path`), `source_id` `s4`, `jurisdiction` `UK`, `tier_required` 1, `licence_class` `ogl` and `attribution_text` for the Open Government Licence. Use `HttpConnector` (declared User-Agent, <= 10 req/s). The `valid_range` comes from the document's in-force dates when present, else the fetch date. Run `python -m src.ingest run --source s4`. Record counts in `docs/corpus-sizes.md`.

Out of scope: point-in-time amendment tracking, S1, S3. Live run: E9-T4.

## Tests
- Unit: `backend/tests/ingest/test_corpus_sizes_doc.py`
- Integration: `backend/tests/integration/test_ingest_s4.py` (real Postgres; stub OpenAI; recorded HTTP fixtures, no web call)

## Acceptance criteria
- [ ] Given recorded HTTP fixtures (no network), when `python -m src.ingest run --source s4` runs, then documents have `jurisdiction` = `UK`, tenant `public`, chunks <= 512 tokens (`backend/tests/integration/test_ingest_s4.py::test_s4_end_state`).
- [ ] Given the run, then every request used the declared User-Agent and stayed <= 10 req/s (`test_ingest_s4.py::test_politeness`).
- [ ] Given a 404 for one manifest entry, then that document is skipped with a `failed` attempt record and the other documents publish (`test_ingest_s4.py::test_partial_failure`).
- [ ] `docs/corpus-sizes.md` lists S4 counts (`backend/tests/ingest/test_corpus_sizes_doc.py::test_has_s4_row`).
