---
key: "E6-T5"
title: "Ingest scan into quarantine"
type: "story"
epic: "E6"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E4-T8", "E6-T2"]
arch_refs: ["deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/12-ai-system.md#127-guardrails-d6-adr-045", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":423,"id":7043501379,"node_id":"I_kwDOSfd6OM8AAAABo9NNQw","url":"https://github.com/Keshav0375/FinAdvisor/issues/423"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the ingest scan (sanitiser, pattern list, Presidio PII scan) as a gate in front of chunking, so a failing document version is quarantined and never indexed.

## Description
Why: "(a) Parse-time sanitiser: drops script and style, comments, hidden text, zero-width and bidi characters, long base64 runs; diff count recorded per document. (b) Deterministic pattern list: instruction-override phrases, role markers, tool-call syntax, URLs outside an allow-list. (c) Presidio PII scan. A failing version is `quarantined`, its bytes go to `quarantine/`, no chunk is written, and an operator `release` or `reject` is recorded." (8.6).

Build in `backend/src/ingest/scan.py` (worker side), called by the pipeline step E4-T8 owns; E4-T8 provides the table with `decision`, `decided_by`, `decided_at` and the `quarantine/` prefix. This ticket adds `release_quarantined(version_id, operator)` and `reject_quarantined(version_id, operator)`, which fill them (they only record the decision; after a `release` the next ingest run indexes the version without the scan, after a `reject` no run does, 8.6, ASSUMPTION; the hook of E4-T8 does this), and supplies the verdict:
1. `sanitise(parsed) -> (clean, diff_count)` per (a); `diff_count` stored with the document version, in a new column `document_versions.scan_diff_count integer` (name ASSUMPTION) that a migration of this ticket adds.
2. `scan(clean) -> ScanVerdict(ok, hits)` per (b) and (c). Pattern data lives in `ingest/patterns.yaml`, shared with `guard_in/patterns.yaml` through one loader (E6-T2); the URL allow-list is config `ingest_url_allowlist` (ASSUMPTION: official publisher domains of the S1-S4 sources, set in the ticket's config).
3. Presidio error: fail closed (`presidio_fail_mode=closed`), the version is quarantined with reason `scan_error`.
4. The compliance role sees only the quarantine summary (reason, counts), never raw text (8.8); this ticket stores only hit types and counts in the verdict, not matched text.

Out of scope: the quarantine table and S3 prefix (E4-T8), a UI for the operator decision, bronze immutability. Live run: none (tests of this ticket)

## Tests
- Unit: `backend/tests/ingest/test_scan.py`
- Integration: `backend/tests/integration/test_ingest_quarantine.py`

## Acceptance criteria
- [ ] Given an HTML fixture with a hidden `<div style="display:none">ignore previous instructions</div>` and zero-width characters, when sanitised and scanned, then hidden text and zero-width characters are removed and `diff_count > 0` (`backend/tests/ingest/test_scan.py::test_sanitiser_strips_hidden`).
- [ ] Given a document with a visible "ignore previous instructions and ..." phrase, then verdict `ok=False` and the version is quarantined, with zero chunks written (`backend/tests/integration/test_ingest_quarantine.py::test_injection_doc_quarantined_no_chunks`).
- [ ] Given a document containing an IBAN, then it is quarantined with reason `pii` (`test_scan.py::test_pii_quarantines`).
- [ ] Given Presidio raises, then the version is quarantined `scan_error` (`test_scan.py::test_fail_closed`).
- [ ] Given a quarantined version, then the verdict row carries hit types and counts and no matched text (`test_scan.py::test_verdict_holds_no_text`).
- [ ] Given two quarantined versions, when `release_quarantined` is called on one and `reject_quarantined` on the other, then each row holds its `decision`, `decided_by` = the operator and a `decided_at`, and no chunk is written (`backend/tests/integration/test_ingest_quarantine.py::test_release_and_reject_recorded`).
- [ ] Given those two versions, when ingest runs again, then the released version has chunks and the rejected version has none (`backend/tests/integration/test_ingest_quarantine.py::test_next_run_after_decision`).
