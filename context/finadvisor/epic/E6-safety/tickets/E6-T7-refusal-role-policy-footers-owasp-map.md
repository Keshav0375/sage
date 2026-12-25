---
key: "E6-T7"
title: "Refusal policy, role policy, licence footers, OWASP map test"
epic: "E6"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E6-T1"]
arch_refs: ["deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":425,"id":7043503362,"node_id":"I_kwDOSfd6OM8AAAABo9NVAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/425"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Centralise refusal reasons, the role x endpoint x output-field policy and licence footers, and add one test per OWASP LLM Top 10 row.

## Description
Why: "the v2 role x tool matrix reduces to role x endpoint x output field, kept as data in the api and tested by a generated matrix test (ASSUMPTION: the v2 `policy.py` idea carries; the table is set in the tickets)"; "the footer is built from the document's `licence_class` and a missing footer blocks release" (8.8). Refusal reasons from 12.2, 12.4, 12.5: `POLICY`, `INSUFFICIENT_CONTEXT`, `NO_FIRM_DOCUMENTATION`, `UNVERIFIED`.

Build:
1. `backend/src/policy/refusal.py`: one enum of refusal reasons, each with a user-safe message (no exception text, 8.1 LLM05); used by E2-T4 and the guards. Only `POLICY` is a $0 refusal (12.2 stage 4). `NO_FIRM_DOCUMENTATION` costs the rerank call (about $0.002, ESTIMATE), and `INSUFFICIENT_CONTEXT` and `UNVERIFIED` come after the answer call.
2. `backend/src/policy/roles.py`: policy as data: `advisor` (answer, citations, own conversations), `compliance` (advisor plus quarantine summary, never raw quarantined text), `admin` (user and tier administration, no answer endpoint). Table role x endpoint x output field; a `allowed(role, endpoint, field)` function; deny by default. Endpoint names are those the api has by build time from E1-E4 (arch 06 interfaces: chat, conversations, quarantine summary, admin); master itself mounts only `/healthz` and `/readyz` and has no router to read, so take the names from the merged E2-T4 / E4-T8 code or arch 06 and do not invent others.
3. `backend/src/policy/footers.py`: `footer_for(licence_class)` for `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`; wording written here from arch 8.8 (the v2 wording lived in `docs/adr`, deleted from master by E0-T16, and is only in git history; ASSUMPTION: `us_gov` text says "unofficial compilation, not an authentic legal text", the other three carry a short attribution line, all four strings are constants in `footers.py` and are under test); unknown or missing class raises, which blocks release of that answer (the citation set must carry a footer for every cited document).
4. `backend/tests/policy/test_owasp_map.py`: one test per LLM01-LLM10 row of 8.1 that imports or exercises the named control (e.g. LLM01 asserts spotlighting and heuristic exist; LLM05 asserts error codes carry no exception text; LLM06 asserts the default path registers zero tools); rows whose control lives in another lane assert the contract (config key, function present) and name the owning ticket.

Out of scope: building controls owned by other lanes (RLS, Kong, spend); `ogl_fca`, `publisher`, `private_demo` classes (dropped).

## Acceptance criteria
- [ ] Given every role x endpoint x output-field combination, when the generated matrix test runs, then only the combinations in the policy table are allowed, and `admin` cannot call the answer endpoint (`backend/tests/policy/test_roles.py::test_matrix_deny_by_default`).
- [ ] Given `compliance` reading a quarantine item, then raw text is absent and only the summary fields are present (`test_roles.py::test_compliance_no_raw_quarantine`).
- [ ] Given a citation whose document has `licence_class=us_gov`, then the answer carries the unofficial-compilation footer; given an unknown class, then release is blocked (`backend/tests/policy/test_footers.py::test_us_gov_footer`, `::test_missing_footer_blocks`).
- [ ] Given each refusal reason, then its message contains no exception text; given an injection hit (`POLICY`), then no model call is made (`backend/tests/policy/test_refusal.py::test_reasons_safe`, `::test_policy_refusal_no_model_call`).
- [ ] Given the OWASP map test file, then it has ten tests, one per LLM01-LLM10, and `pytest backend/tests/policy/test_owasp_map.py` passes (`::test_llm01` ... `::test_llm10`).
