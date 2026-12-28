---
key: "E4-T6"
title: "S1 SEC 497K fund prospectus connector, 50-fund sample"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T3"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":399,"id":7043478447,"node_id":"I_kwDOSfd6OM8AAAABo9Lzrw","url":"https://github.com/Keshav0375/FinAdvisor/issues/399"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Ingest a 50-fund sample of SEC 497K filings over the HTTP fetch connector into tenant `public` with `jurisdiction` US, respecting SEC fair access.

## Description
Why: "S1 (SEC 497K, 50-fund sample, script)" (05 5.6, D10) and "SEC <= 10 req/s cap" (06 6.7). Fee tables and fund facts are the numeric content the numeric gate and golden set rely on.

Build `backend/src/ingest/sec497k.py`: `corpus/s1_sec497k/manifest.json` lists the 50 funds (CIK, accession number); the connector fetches the filing documents with the declared `CONNECTOR_USER_AGENT` (SEC requires a contact in it) at <= 10 req/s; parse HTML to sections with the fee table kept as its own section (`section_path` includes the table caption); `source_id` `s1`, `jurisdiction` US, `tier_required` 1, `licence_class` `sec_filing`. Run `python -m src.ingest run --source s1`. Record counts in `docs/corpus-sizes.md`.

Out of scope: other form types, XBRL, S4, S3. If the 50-fund sample exceeds the 2,000-2,600 chunk frame, record the number and cut the sample; do not raise the frame (ASSUMPTION). Live run: E9-T4.

## Tests
- Unit: `backend/tests/ingest/test_sec497k_parser.py`, `backend/tests/ingest/test_corpus_sizes_doc.py`
- Integration: `backend/tests/integration/test_ingest_s1.py` (real Postgres; stub OpenAI; committed fixtures, no web call)

## Acceptance criteria
- [ ] Given recorded fixtures for 3 funds, when the connector runs, then each filing yields a fee-table section whose text contains the expected expense-ratio string (`backend/tests/ingest/test_sec497k_parser.py::test_fee_table_section`).
- [ ] Given the full manifest in a dry-run, then it lists exactly 50 distinct filings (`test_sec497k_parser.py::test_manifest_has_50`).
- [ ] Given the run, then every request carries the User-Agent and the rate stays <= 10 req/s (`backend/tests/integration/test_ingest_s1.py::test_politeness`).
- [ ] Given a second run, then no new rows and 0 embed calls (`test_ingest_s1.py::test_identical_bytes_noop`).
- [ ] `docs/corpus-sizes.md` lists S1 counts (`backend/tests/ingest/test_corpus_sizes_doc.py::test_has_s1_row`).
