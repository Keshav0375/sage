---
key: "E4-T4"
title: "S3 EUR-Lex connector"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T3"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27", "deep-dive/06-interfaces-and-contracts.md#67-connector-contract-d10-d11", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":397,"id":7043476523,"node_id":"I_kwDOSfd6OM8AAAABo9LsKw","url":"https://github.com/Keshav0375/FinAdvisor/issues/397"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Ingest the S3 EUR-Lex source (EU texts) through the committed-file connector into tenant `public` with `jurisdiction` EU.

## Description
Why: "Phase 2 adds S3 (EUR-Lex, committed) ... Sizes of S1/S3/S4 unmeasured; target ~2,000-2,600 chunks for S1-S4" (05 5.6, D10); committed-file is one of the two connector implementations.

Build in `backend/src/ingest/`: `eurlex.py` parser (Formex or HTML to sections with `section_path`) over a committed document set under `corpus/s3_eurlex/` (a small named list of EU instruments relevant to advice and fund rules; the list is a file `corpus/s3_eurlex/manifest.json` with CELEX ids, fetch date and licence note). Documents get `source_id` `s3`, `jurisdiction` `EU`, `tier_required` 1, `licence_class` `eu_consolidated_ccby` and `attribution_text` per EUR-Lex reuse notice. Run `python -m src.ingest run --source s3` through the T3 pipeline. Record the measured document count and chunk count in the ticket's PR and in `docs/corpus-sizes.md` (the arch marks sizes UNMEASURED).

Out of scope: S4, S1, the golden set (E5-T3), translation (English only, ASSUMPTION: arch is silent on language). Live run: E9-T4.

## Tests
- Unit: `backend/tests/ingest/test_eurlex_parser.py`, `backend/tests/ingest/test_corpus_sizes_doc.py`
- Integration: `backend/tests/integration/test_ingest_s3.py` (real Postgres; stub OpenAI; committed fixtures, no web call)

## Acceptance criteria
- [ ] Given the committed manifest, when `python -m src.ingest run --source s3` runs, then every document has `jurisdiction` = `EU`, tenant `public`, chunks <= 512 tokens (`backend/tests/integration/test_ingest_s3.py::test_s3_end_state`).
- [ ] Given a second run, then no new rows and 0 embed calls (`test_ingest_s3.py::test_identical_bytes_noop`).
- [ ] Given a fixture with an unsupported structure, then the parser raises a typed `ParseError` and the job is `failed`, not partially published (`backend/tests/ingest/test_eurlex_parser.py::test_bad_structure`).
- [ ] `docs/corpus-sizes.md` lists S3 document and chunk counts (`pytest backend/tests/ingest/test_corpus_sizes_doc.py::test_has_s3_row`).
