---
key: "E3-T9"
title: "Degraded, refusal and error UI, footers"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E3-T8", "E2-T12"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "decision-logs.md#adr-062-budget-per-tenant-with-reservations", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache", "deep-dive/17-frontend.md#178-design-system-and-accessibility", "deep-dive/17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces", "deep-dive/08-security-and-privacy.md#87-data-egress-and-the-demo-posture"]
issue: {"repo":"Keshav0375/FinAdvisor","number":437,"id":7043516755,"node_id":"I_kwDOSfd6OM8AAAABo9OJUw","url":"https://github.com/Keshav0375/FinAdvisor/issues/437"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The chat screen shows the `degraded` and `refusal` events, errors with retry rules, a standing disclaimer and a licence footer for cited documents.

## Description
Why: "`refusal`: `NO_FIRM_DOCUMENTATION` ..., `INSUFFICIENT_CONTEXT`, `UNVERIFIED` or policy refusals; escalate offer" and "`degraded`: a lower model tier or retrieval-only mode is serving" (06 6.2). "The footer is built from the document's `licence_class` and a missing footer blocks release" (8.8). The disclaimer is exactly "informational only, no personalised advice; not an authorised firm" (8.7).

Build in `frontend/src/features/chat/`:
1. `RefusalNotice`: its own text for `NO_FIRM_DOCUMENTATION`, `INSUFFICIENT_CONTEXT`, `UNVERIFIED`, `POLICY` (event field `reason`); an unknown value shows a general refusal with the value. Never shows model text. The "escalate" offer is disabled text only (no route in the arch).
2. `DegradedBanner`: `answer_model_unavailable` shows "a lighter model is answering"; `retrieval_only` shows the sources-only text; if both arrive in one turn, sources only wins. `meta.retrieval_degraded` true also shows a banner. A used-up budget is not an error (06 6.1), so the sources-only text is: "Showing sources only. A written answer is not available now, for example because the monthly budget is used up." A cached answer shows no banner. ASSUMPTION: the arch sends no budget code.
3. `ErrorNotice`, from the turn state of E3-T7:
   - `RATE_LIMITED`: "Too many requests. Try again in N seconds", N from `Retry-After`; Retry is off until then.
   - `BUSY` (HTTP 429 or `error` event): "The service is busy. Try again shortly."
   - `INPUT_TOO_LONG` (413): "Your message is too long. Shorten it and send it again."
   - All others (`FORBIDDEN`, `NOT_FOUND`, `WRONG_CELL`, `UNREADABLE`, `UNAVAILABLE`, `GUARD_ERROR`, `UPSTREAM_INTERRUPTED`, `IDEMPOTENCY_KEY_REUSED`, `NETWORK`, `CONNECTION_LOST`, unknown): "Something went wrong. Please try again."
   - `UNAUTHENTICATED` shows no notice; E3-T5 handles it.
   - A Retry button shows only when `retryable`; it calls the retry of E3-T7.
   - When `requestId` is there, show "Reference: <id>" (17.12). No text needs it.
4. `DisclaimerFooter` (always visible under the question box) and `LicenceFooter` under an answer: one line per different `licence_class` of its citations. The classes and texts are a typed map in `licence.ts`: `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`, `synthetic`, `sec_filing`. ASSUMPTION for the texts (the arch points to v2 wording and does not quote it): "Source: US eCFR. Unofficial compilation, not authentic." / "Source: EUR-Lex consolidated text, not authentic. CC BY 4.0." / "Source: ESMA. Text changed from the original." / "Contains public sector information licensed under the Open Government Licence v3.0." The class names `synthetic` and `sec_filing` are new (ASSUMPTION). The text of `synthetic` is "Synthetic demo document. Not a real firm document." (ASSUMPTION) and of `sec_filing` "Source: SEC EDGAR, filed by the fund. Not investment advice." (ASSUMPTION). An unknown class shows no footer and logs a console warning.

Out of scope: escalation flow, per-role screens, Playwright (E3-T13), live run: E9-T2.

## Tests
- Unit: `frontend/src/features/chat/Refusal.test.tsx`, `frontend/src/features/chat/Degraded.test.tsx`, `frontend/src/features/chat/Error.test.tsx`, `frontend/src/features/chat/Footer.test.tsx`
- Integration: `frontend/src/app/notices.int.test.tsx` (the composed chat screen with the mock api)

## Acceptance criteria
- [ ] Given `refusal NO_FIRM_DOCUMENTATION`, then its text shows, no answer text shows, the disclaimer is visible; each of the 4 reasons has its own text (`frontend/src/features/chat/Refusal.test.tsx::test_refusal_codes`).
- [ ] Given `retrieval_only`, also after `answer_model_unavailable`, then only the sources-only banner shows; given `answer_model_unavailable` alone, the lighter-model banner (`Degraded.test.tsx::test_modes`).
- [ ] Given `retrieval_only`, then the text names the monthly budget as a possible cause and no error notice shows (`Degraded.test.tsx::test_budget_copy`).
- [ ] Given 429 `RATE_LIMITED` with 12 s, then the text shows 12 seconds and Retry is off until they pass (fake timers); given `BUSY`, the busy text shows (`Error.test.tsx::test_429_messages`).
- [ ] Given `INPUT_TOO_LONG` with no `request_id`, then the too-long text shows and there is no Retry button (`Error.test.tsx::test_input_too_long`).
- [ ] Given `NOT_FOUND` with no `request_id`, then the general text shows and no Retry button (`Error.test.tsx::test_not_found`).
- [ ] Given `UNREADABLE`, and an unknown code, then the general text shows (`Error.test.tsx::test_general_error`).
- [ ] Given `error UPSTREAM_INTERRUPTED retryable=true`, when Retry is clicked, then a new POST is made with a different `Idempotency-Key` (`Error.test.tsx::test_retry_new_key`).
- [ ] Given an error with `requestId`, then "Reference: <id>" shows; without it, no reference line (`Error.test.tsx::test_reference`).
- [ ] Given `DisclaimerFooter`, then it renders exactly "informational only, no personalised advice; not an authorised firm" (`Footer.test.tsx::test_disclaimer_text`).
- [ ] Given citations of `us_gov` and `ogl` (two of one class count once), then both lines show; `licence.ts` has the six classes and each has text; an unknown class shows nothing and warns (`Footer.test.tsx::test_licence_footers`).
- [ ] Given the mock api, then a refusal question shows the refusal and disclaimer; a cited answer shows its licence footer; a `retrieval_only` question shows the banner (`frontend/src/app/notices.int.test.tsx::test_refusal_footer_degraded`).
- [ ] Given a mock 429 and then a mock `error` event, then the right notice shows and Retry gets the answer (`notices.int.test.tsx::test_error_and_retry`).
- [ ] `axe-core` finds no violation in each notice (in `Refusal.test.tsx::test_axe`, `Degraded.test.tsx::test_axe`, `Error.test.tsx::test_axe`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0; the coverage limit holds.
