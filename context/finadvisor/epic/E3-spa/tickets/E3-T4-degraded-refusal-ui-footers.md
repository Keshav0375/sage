---
key: "E3-T4"
title: "Degraded and refusal UI, disclaimer and licence footers"
epic: "E3"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E3-T3", "E2-T5"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers"]
issue: {"repo":"Keshav0375/FinAdvisor","number":437,"id":7043516755,"node_id":"I_kwDOSfd6OM8AAAABo9OJUw","url":"https://github.com/Keshav0375/FinAdvisor/issues/437"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
The chat screen shows the `degraded` and `refusal` events, retryable errors, and a standing disclaimer plus a licence footer for cited documents.

## Description
Why: "`refusal`: `NO_FIRM_DOCUMENTATION` (gate failed; costs the rerank call, about $0.002, ESTIMATE), `INSUFFICIENT_CONTEXT` (`sufficient=false`), `UNVERIFIED` or policy refusals; escalate offer" and "`degraded`: a lower model tier or retrieval-only mode is serving" (6.2). "The footer is built from the document's `licence_class` and a missing footer blocks release" (8.8). The standing disclaimer text is: demo, informational only, no personalised advice (12.4).

Build in `frontend/src/chat/`:
1. `RefusalNotice`: distinct copy per code `NO_FIRM_DOCUMENTATION`, `INSUFFICIENT_CONTEXT`, `UNVERIFIED`, `POLICY`; unknown codes show a generic refusal with the code. Never shows model text. The "escalate" offer is rendered as disabled text only (the escalation route is TBD in the arch, not planned).
2. `DegradedBanner`: on `degraded` shows "a lighter model is answering" or "showing sources only" for retrieval-only mode, keyed on the payload mode; and when `meta.retrieval_degraded` is true.
3. `ErrorNotice`: `error` codes `UPSTREAM_INTERRUPTED`, `RATE_LIMITED` (with Retry-After seconds from the HTTP 429), `BUSY`, `UNAVAILABLE`, `GUARD_ERROR`, `WRONG_CELL`; a Retry button when `retryable`, which calls T2's retry with a new Idempotency-Key.
4. `DisclaimerFooter` (always visible under the input) and `LicenceFooter` under an answer, one line per distinct `licence_class` among its citations: `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`. The footer wording is a typed map in `frontend/src/chat/licence.ts`. ASSUMPTION: the `citation` payload carries `licence_class` or the api sends the footer text; if neither is in the contract frozen in E2-T4, the owner of E2-T4 adds it (raised as a question). E2-T4 must carry licence_class in the citation payload (open question for arch 6.2). An unknown class renders no footer and logs a console warning, and a unit test lists every known class so a new one fails the test.

Out of scope: escalation flow, per-role screens.

## Acceptance criteria
- [ ] Given a `refusal NO_FIRM_DOCUMENTATION` event, when rendered, then the refusal copy shows, no answer text shows, and the disclaimer is still visible (`frontend/src/chat/Refusal.test.tsx::test_refusal_codes`).
- [ ] Given `degraded` with retrieval-only mode, then the sources-only banner shows; given a lower-tier mode, the lighter-model banner (`Degraded.test.tsx::test_modes`).
- [ ] Given `error UPSTREAM_INTERRUPTED retryable=true`, when Retry is clicked, then a new POST is made with a different `Idempotency-Key` (`Error.test.tsx::test_retry_new_key`).
- [ ] Given citations with classes `us_gov` and `ogl`, then both footer lines render; given every class in `licence.ts`, then each has non-empty text (`Footer.test.tsx::test_licence_footers`).
- [ ] `npm run typecheck` and `npm run test` exit 0.
