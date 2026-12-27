---
key: "E3-T5"
title: "Degraded and refusal UI, disclaimer and licence footers"
epic: "E3"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E3-T4", "E2-T10"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "decision-logs.md#adr-062-budget-per-tenant-with-reservations", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":437,"id":7043516755,"node_id":"I_kwDOSfd6OM8AAAABo9OJUw","url":"https://github.com/Keshav0375/FinAdvisor/issues/437"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The chat screen shows the `degraded` and `refusal` events, retryable errors, and a standing disclaimer plus a licence footer for cited documents.

## Description
Why: "`refusal`: `NO_FIRM_DOCUMENTATION` (gate failed; costs the rerank call, about $0.001, ESTIMATE), `INSUFFICIENT_CONTEXT` (`sufficient=false`), `UNVERIFIED` or policy refusals; escalate offer" and "`degraded`: a lower model tier or retrieval-only mode is serving" (6.2). "The footer is built from the document's `licence_class` and a missing footer blocks release" (8.8). The standing disclaimer text is exactly "informational only, no personalised advice; not an authorised firm" (8.7).

Build in `frontend/src/chat/`:
1. `RefusalNotice`: distinct copy per code `NO_FIRM_DOCUMENTATION`, `INSUFFICIENT_CONTEXT`, `UNVERIFIED`, `POLICY`; unknown codes show a generic refusal with the code. Never shows model text. The "escalate" offer is rendered as disabled text only (the escalation route is TBD in the arch, not planned).
2. `DegradedBanner`: on `degraded {reason}` shows "a lighter model is answering" for `answer_model_unavailable` or "showing sources only" for `retrieval_only` (if both arrive in one turn, sources only wins); and when `meta.retrieval_degraded` is true. A used-up budget is not an error: "A tenant over its budget gets the cached answer if there is one, else passages only" (06 6.1), with the same reason `retrieval_only`. So the sources-only copy says: "Showing sources only. A written answer is not available now, for example because the monthly budget is used up." A cached answer shows no banner. ASSUMPTION: the arch sends no separate budget code, so the SPA cannot name the budget as the certain cause.
3. `ErrorNotice`: `error` codes `UPSTREAM_INTERRUPTED`, `RATE_LIMITED`, `BUSY`, `UNAVAILABLE`, `GUARD_ERROR`, `WRONG_CELL`. `RATE_LIMITED` (HTTP 429): "Too many requests. Try again in N seconds", N from `Retry-After`; the Retry button is disabled until then. `BUSY` (HTTP 429 or SSE `error`): "The service is busy. Try again shortly." `INPUT_TOO_LONG` (413, from the WAF or the api): "Your message is too long. Shorten it and send it again." `NOT_FOUND`, `UNREADABLE` (E3-T3: the body cannot be read) and any code not named here show the general error: "Something went wrong. Please try again." (06 6.1; ASSUMPTION: `NOT_FOUND` uses the general text). None of these needs a `request_id`. A Retry button shows only when `retryable`; it calls E3-T3's retry with a new `Idempotency-Key`.
4. `DisclaimerFooter` (always visible under the input) and `LicenceFooter` under an answer, one line per distinct `licence_class` among its citations: `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`. The footer wording is a typed map in `frontend/src/chat/licence.ts`. `licence_class` is a field of the `citation` payload (E2-T9). An unknown class renders no footer and logs a console warning, and a unit test lists every known class so a new one fails the test.

Out of scope: escalation flow, per-role screens.

## Acceptance criteria
- [ ] Given a `refusal NO_FIRM_DOCUMENTATION` event, when rendered, then the refusal copy shows, no answer text shows, and the disclaimer is still visible (`frontend/src/chat/Refusal.test.tsx::test_refusal_codes`).
- [ ] Given `degraded {reason: retrieval_only}`, also after `answer_model_unavailable`, then only the sources-only banner shows; given `answer_model_unavailable` alone, the lighter-model banner (`Degraded.test.tsx::test_modes`).
- [ ] Given `degraded {reason: retrieval_only}`, then the banner text names the monthly budget as a possible cause and no error notice shows (`Degraded.test.tsx::test_budget_copy`).
- [ ] Given 429 `RATE_LIMITED` with `retry_after_s: 12`, then the too-many-requests copy shows 12 seconds and Retry is disabled until they pass (fake timers); given `BUSY`, the busy copy shows (`Error.test.tsx::test_429_messages`).
- [ ] Given `INPUT_TOO_LONG` with no `request_id`, then the too-long copy shows and there is no Retry button (`Error.test.tsx::test_input_too_long`).
- [ ] Given `NOT_FOUND` with no `request_id`, then the general error shows and there is no Retry button (`Error.test.tsx::test_not_found`).
- [ ] Given `UNREADABLE`, and given an unknown code, then the general error shows (`Error.test.tsx::test_general_error`).
- [ ] Given `error UPSTREAM_INTERRUPTED retryable=true`, when Retry is clicked, then a new POST is made with a different `Idempotency-Key` (`Error.test.tsx::test_retry_new_key`).
- [ ] Given `DisclaimerFooter`, then it renders exactly "informational only, no personalised advice; not an authorised firm" (`Footer.test.tsx::test_disclaimer_text`).
- [ ] Given citations with classes `us_gov` and `ogl`, then both footer lines render; given every class in `licence.ts`, then each has non-empty text (`Footer.test.tsx::test_licence_footers`).
- [ ] `npm run typecheck` and `npm run test` exit 0.
