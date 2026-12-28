---
key: "E6-T3"
title: "Numeric gate: every number must appear in cited text"
type: "story"
epic: "E6"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E6-T1", "E2-T11"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":421,"id":7043499384,"node_id":"I_kwDOSfd6OM8AAAABo9NFeA","url":"https://github.com/Keshav0375/FinAdvisor/issues/421"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add verifier step 3: every number in a sentence must appear in the `quote`s of that sentence's citations, and expose its false-reject rate for measurement.

## Description
Why: "Numeric gate: every number in the sentence appears in the quotes of that sentence's citations (regex; normalises `1,000`, `1.000`, `%`)" (12.5); "its false-reject rate is measured in the eval harness (v2 proposed <= 3%, a measured value is still open)" (8.6). Each sentence carries `citations: [{source, quote}]`; T1 has already checked that each `source` label is a passage of this request and each `quote` is a substring of the re-read chunk.

Build in `backend/src/guard_out/numeric_gate.py` and wire it into `verify_sentence` after T1's checks (E2-T11 already calls `verify_sentence`):
1. `extract_numbers(text)`: integers, decimals, thousands separators (`1,000`, `1.000`, `1 000`), percentages, currency symbols stripped; normalize to a canonical decimal string. Section numbers such as `Article 12(3)` are not treated as figures; years are checked like any other number: ASSUMPTION a conservative exclusion list (ordinals, `Art.`/`§`/`Section` followed by number); the exclusion set is data in the module and its effect is reported by the eval.
2. `numeric_gate(sentence, quotes) -> GateResult(ok, missing=[...])`, where `quotes` are only those of this sentence's citations (not the chunk text, not another sentence's quotes); failing returns `reason=number_not_in_citation` from `verify_sentence`.
3. A counter `numeric_gate_reject_total` and a per-run `false_reject_rate` helper that E5 can call on golden answers known to be correct.

Out of scope: unit conversion or arithmetic (a computed figure that is not in the quotes is rejected by design), word numbers ("five"). Live run: E9-T1.

## Tests
- Unit: `backend/tests/guard_out/test_numeric_gate.py`
- Integration: none. The gate is pure logic on strings; it touches no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] Given sentence "The fee is 1,000 EUR" and quote "a fee of 1.000 EUR", then `ok=True` (`backend/tests/guard_out/test_numeric_gate.py::test_separator_normalisation`).
- [ ] Given sentence "The limit is 25%" and a quote containing only "20%", then `ok=False, missing=["25"]` and `verify_sentence` returns `number_not_in_citation` (`test_numeric_gate.py::test_number_not_in_quotes_rejected`).
- [ ] Given a number that is in the cited chunk, or in another sentence's quote, but not in this sentence's quotes, then it is rejected (`test_numeric_gate.py::test_only_own_quotes_count`).
- [ ] Given two citations on one sentence with one figure in each quote, then it passes (`test_numeric_gate.py::test_numbers_across_own_quotes`).
- [ ] Given sentence "The limit is 2,000 EUR" and a quote that lacks 2000, then `ok=False, missing=["2000"]` (`test_numeric_gate.py::test_year_like_amount_checked`).
- [ ] Given a sentence with no figures, then the gate passes (`test_numeric_gate.py::test_no_numbers_passes`).
- [ ] Given "Article 12(3) applies" with a quote naming Article 12(3), then it passes; given a year 2024 present in the quote, it passes (`test_numeric_gate.py::test_reference_numbers_excluded`).
- [ ] Given a 20-sentence correct fixture set (`backend/tests/fixtures/numeric_ok.jsonl`), then `false_reject_rate` is computed and printed (the measured value goes into the E6-T6 report; no threshold asserted here) (`test_numeric_gate.py::test_false_reject_rate_reported`).
