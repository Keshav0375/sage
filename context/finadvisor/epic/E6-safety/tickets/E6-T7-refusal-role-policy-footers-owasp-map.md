---
key: "E6-T7"
title: "Refusal policy, role policy, licence footers, OWASP map test"
type: "story"
epic: "E6"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E6-T1", "E6-T2", "E6-T3", "E6-T4", "E6-T5"]
arch_refs: ["deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":425,"id":7043503362,"node_id":"I_kwDOSfd6OM8AAAABo9NVAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/425"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Centralise refusal reasons, the role x endpoint x output-field policy and licence footers, and add one test per OWASP LLM Top 10 row.

## Description
Why: "the v2 role x tool matrix reduces to role x endpoint x output field, kept as data in the api and tested by a generated matrix test (ASSUMPTION: the v2 `policy.py` idea carries; the table is set in the tickets)"; "the footer is built from the document's `licence_class` and a missing footer blocks release" (8.8). Refusal reasons from 12.2, 12.4, 12.5: `POLICY`, `INSUFFICIENT_CONTEXT`, `NO_FIRM_DOCUMENTATION`, `UNVERIFIED`.

Build:
1. `backend/src/policy/refusal.py`: one enum of refusal reasons, each with a user-safe message (no exception text, 8.1 LLM05); used by E2-T11 and the guards. Only `POLICY` is a $0 refusal (12.2 stage 4). `NO_FIRM_DOCUMENTATION` costs the rerank call (about $0.001, ESTIMATE), and `INSUFFICIENT_CONTEXT` and `UNVERIFIED` come after the answer call.
2. `backend/src/policy/roles.py`: policy as data: `advisor` (answer, citations, own conversations), `compliance` (advisor plus quarantine summary, never raw quarantined text), `admin` (user and tier administration, no answer tools); `POST /v1/chat` has the role `any` (06 6.1). Table role x endpoint x output field; a `allowed(role, endpoint, field)` function; deny by default. Endpoint names are the arch 06 6.1 routes: `GET /v1/me`; `POST /v1/chat`; `GET /v1/chat/{turn_id}/events`; `GET /v1/conversations`, `GET /v1/conversations/{id}`, `GET /v1/conversations/{id}/messages`, `DELETE /v1/conversations/{id}`; `POST /v1/messages/{id}/feedback`; `GET /healthz`; `GET /readyz`. Admin, escalation and quarantine routes are TBD there: do not invent them.
3. `backend/src/policy/footers.py`: `footer_for(licence_class)` for `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`, `sec_filing`, `synthetic`; wording written here from arch 8.8 (the v2 wording lived in `docs/adr`, deleted from master by E0-T16, and is only in git history; ASSUMPTION: `us_gov` text says "unofficial compilation, not an authentic legal text", the others carry a short attribution line (ASSUMPTION: the class names `sec_filing` and `synthetic` are new; `sec_filing` = "Source: SEC EDGAR, filed by the fund. Not investment advice."; `synthetic` = "Synthetic demo document. Not a real firm document."), all six strings are constants in `footers.py` and are under test); unknown or missing class raises, which blocks release of that answer (the citation set must carry a footer for every cited document). `chat_pipeline` calls `footer_for` for each cited `licence_class` before release; on a raise the sentence is dropped (ASSUMPTION).
4. `backend/tests/policy/test_owasp_map.py`: one test per LLM01-LLM10 row of 8.1 that imports or exercises the named control (e.g. LLM01 asserts spotlighting and heuristic exist; LLM05 asserts error codes carry no exception text; LLM06 asserts the default path registers zero tools); rows whose control lives in another lane assert the contract (config key, function present) and name the owning ticket.

Out of scope: building controls owned by other lanes (RLS, Kong, spend); `ogl_fca`, `publisher`, `private_demo` classes (dropped). Live run: E9-T1.

## Tests
- Unit: `backend/tests/policy/test_roles.py`, `backend/tests/policy/test_footers.py`, `backend/tests/policy/test_refusal.py`, `backend/tests/policy/test_owasp_map.py`
- Integration: `backend/tests/integration/test_chat_footers.py`

## Acceptance criteria
- [ ] Given every role x endpoint x output-field combination, when the generated matrix test runs, then only the combinations in the policy table are allowed (`backend/tests/policy/test_roles.py::test_matrix_deny_by_default`).
- [ ] Given `compliance` reading a quarantine item, then raw text is absent and only the summary fields are present (`test_roles.py::test_compliance_no_raw_quarantine`).
- [ ] Given a citation whose document has `licence_class=us_gov`, then the answer carries the unofficial-compilation footer; given an unknown class, then release is blocked (`backend/tests/policy/test_footers.py::test_us_gov_footer`, `::test_missing_footer_blocks`); given `synthetic` or `sec_filing`, then the footer is exactly its string above (`::test_synthetic_footer`, `::test_sec_filing_footer`).
- [ ] Given each refusal reason, then its message contains no exception text; given an injection hit (`POLICY`), then no model call is made (`backend/tests/policy/test_refusal.py::test_reasons_safe`, `::test_policy_refusal_no_model_call`).
- [ ] Given the OWASP map test file, then it has ten tests, one per LLM01-LLM10, and `pytest backend/tests/policy/test_owasp_map.py` passes (`::test_llm01` ... `::test_llm10`).
- [ ] Given `POST /v1/chat` whose cited document has an unknown `licence_class`, then that sentence is in no `delta` (`backend/tests/integration/test_chat_footers.py::test_unknown_class_not_released`).
