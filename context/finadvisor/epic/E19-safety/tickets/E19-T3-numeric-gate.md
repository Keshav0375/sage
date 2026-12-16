---
key: "E19-T3"
title: "Numeric gate: every number must appear in cited text"
epic: "E19"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E19-T1", "E15-T4"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-citation-ranges", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-044", "decision-logs.md#adr-045"]
issue: {"repo":"Keshav0375/FinAdvisor","number":421,"id":7043499384,"node_id":"I_kwDOSfd6OM8AAAABo9NFeA","url":"https://github.com/Keshav0375/FinAdvisor/issues/421"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Add verifier step 3: every number in a sentence must appear in the `cited_text` of that sentence's citations, and expose its false-reject rate for measurement.

## Description
Why: "Numeric gate: every number in the sentence appears in the `cited_text` of that sentence's citations (regex; normalises `1,000`, `1.000`, `%`)" (12.5); "its false-reject rate is measured in the eval harness (v2 proposed <= 3%, a measured value is still open)" (8.6).

Build in `backend/src/guard_out/numeric_gate.py` and wire it into `verify_sentence` after T1's checks (E15-T4 already calls `verify_sentence`):
1. `extract_numbers(text)`: integers, decimals, thousands separators (`1,000`, `1.000`, `1 000`), percentages, currency symbols stripped; normalize to a canonical decimal string. Dates and section numbers such as `Article 12(3)` are not treated as figures: ASSUMPTION a conservative exclusion list (ordinals, `Art.`/`§`/`Section` followed by number, four-digit years in 1900-2100); the exclusion set is data in the module and its effect is reported by the eval.
2. `numeric_gate(sentence, cited_texts) -> GateResult(ok, missing=[...])`; failing returns `reason=number_not_in_citation` from `verify_sentence`.
3. A counter `numeric_gate_reject_total` and a per-run `false_reject_rate` helper that E18 can call on golden answers known to be correct.

Out of scope: unit conversion or arithmetic (a computed figure that is not in the text is rejected by design), word numbers ("five").

## Acceptance criteria
- [ ] Given sentence "The fee is 1,000 EUR" and `cited_text` "a fee of 1.000 EUR", then `ok=True` (`backend/tests/guard_out/test_numeric_gate.py::test_separator_normalisation`).
- [ ] Given sentence "The limit is 25%" and `cited_text` containing only "20%", then `ok=False, missing=["25"]` and `verify_sentence` returns `number_not_in_citation` (`test_numeric_gate.py::test_number_not_in_cited_text_rejected`).
- [ ] Given a sentence with no figures, then the gate passes (`test_numeric_gate.py::test_no_numbers_passes`).
- [ ] Given "Article 12(3) applies" with cited text naming Article 12(3), then it passes; given a year 2024 present in the text, it passes (`test_numeric_gate.py::test_reference_numbers_excluded`).
- [ ] Given a 20-sentence correct fixture set (`backend/tests/fixtures/numeric_ok.jsonl`), then `false_reject_rate` is computed and printed (the measured value goes into the E19-T6 report; no threshold asserted here) (`test_numeric_gate.py::test_false_reject_rate_reported`).
