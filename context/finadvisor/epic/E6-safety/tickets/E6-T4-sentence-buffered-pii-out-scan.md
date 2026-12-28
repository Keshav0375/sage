---
key: "E6-T4"
title: "Sentence-buffered PII-out scan"
type: "story"
epic: "E6"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T11", "E6-T1", "E6-T2"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#127-guardrails-d6-adr-045", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":422,"id":7043500396,"node_id":"I_kwDOSfd6OM8AAAABo9NJbA","url":"https://github.com/Keshav0375/FinAdvisor/issues/422"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add verifier step 4: a Presidio scan of each sentence before release, dropping a sentence that contains PII.

## Description
Why: "4. PII-out scan (Presidio) and footer/disclaimer check. A failed sentence is dropped and counted (`verifier_fail`)" (12.5); output layer "citation verifier, numeric gate, PII-out scan, disclaimer footer" (12.7). LLM02 control: "PII-out scan per sentence" (8.1).

Build in `backend/src/guard_out/pii_out.py`, called from `verify_sentence` (E2-T11 buffers sentences and calls it):
1. `scan_sentence(text) -> PiiResult(ok, entities)` run in the process pool of E6-T2, with its Presidio engine and `en_core_web_sm` (the api process loads no engine of its own). Entity set from `presidio_entities` config; ASSUMPTION default = PERSON-excluded set (EMAIL_ADDRESS, PHONE_NUMBER, IBAN_CODE, CREDIT_CARD, US_SSN, IP_ADDRESS), because PERSON would reject legitimate regulator and firm names in a public corpus.
2. A hit returns `reason=pii_out` and the sentence is dropped by the caller; entity types are counted, values never logged.
3. Presidio error: fail closed, the sentence is dropped (not released unverified).
4. Per-sentence latency histogram; the 10 / 30 ms per-sentence budget (12.2 stage 12) is checked in E6-T6.

Out of scope: input-side pseudonymization (T2), measuring recall (T6). Live run: E9-T1.

## Tests
- Unit: `backend/tests/guard_out/test_pii_out.py`
- Integration: none. The scan needs no service; it touches no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] Given a sentence containing an email address, when scanned, then `ok=False, reason=pii_out` and the email never appears in logs (`backend/tests/guard_out/test_pii_out.py::test_email_dropped`, `::test_no_value_in_logs`).
- [ ] Given a sentence naming "European Securities and Markets Authority", then it passes (`test_pii_out.py::test_org_names_pass`).
- [ ] Given the Presidio engine raises, then the sentence is not released (`test_pii_out.py::test_fail_closed_drops`).
- [ ] Given `guard_in` and `guard_out`, then they submit to one pool and the api process builds no `AnalyzerEngine` (`test_pii_out.py::test_one_presidio_pool`).
- [ ] Given a verified sentence with an email, then `verify_sentence` returns `pii_out` (`backend/tests/guard_out/test_pii_out.py::test_verify_sentence_drops`).
