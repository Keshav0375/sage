---
key: "E3-T13"
title: "Playwright: login, streamed answer, refusal, 401, history, accessibility"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T5", "E3-T9", "E3-T10", "E3-T12"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":438,"id":7043517706,"node_id":"I_kwDOSfd6OM8AAAABo9ONCg","url":"https://github.com/Keshav0375/FinAdvisor/issues/438"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Playwright specs drive the built SPA against a stub Cognito and a stub api for login, a streamed cited answer, a refusal, and a 401, and run in CI.

## Description
Why: the stack lists "Tests: vitest, Playwright" (4.4, ADR-052). Specs run without AWS or live LLM calls: a small Node stub server (`frontend/e2e/stub/`) serves `/oauth2/authorize` (redirects back with a code), `/oauth2/token`, `GET /v1/me`, and `POST /v1/chat` replaying fixed SSE streams (events as in 6.2, including a `: ping` and `id:` values). A second mode targets a built env through `E2E_BASE_URL` and is run by hand (not in CI). In this mode no stub starts, only `login.spec.ts` and `answer.spec.ts` run, and the login step uses `E2E_USERNAME` and `E2E_PASSWORD` (ASSUMPTION).

Build in `frontend/e2e/` with `playwright.config.ts` (Chromium only, webServer = `vite preview` plus the stub):
1. `login.spec.ts`: click sign in, land back signed in with the display name; assert no token in localStorage, sessionStorage or cookies.
2. `answer.spec.ts`: ask, see sentences appear one by one (stub emits with delays), markers numbered, click a marker and see the cited text, disclaimer and licence footer visible.
3. `refusal.spec.ts`: stub returns `refusal NO_FIRM_DOCUMENTATION`: refusal copy shown, no answer text.
4. `unauth.spec.ts`: stub `/v1/chat` returns 401 `UNAUTHENTICATED`: session cleared and signed-out screen shown.
5. CI: add a `frontend-e2e` job to the existing CI workflow (update `tests/ci/test_ci_workflow.py` to expect it) that runs `npx playwright install --with-deps chromium` and `npm run e2e`. If E7-T5 has already reshaped the workflow, add the job there. Upload the Playwright report as an artifact on failure.

Out of scope: live-env tests in CI (the by-hand `E2E_BASE_URL` mode is in scope), visual regression, the injection and PII sets (E5/E6).

## Acceptance criteria
- [ ] Given `npm run e2e` in `frontend/`, when it runs, then the four spec files pass with 0 failures on a clean checkout (command exit 0).
- [ ] Given `answer.spec.ts`, then it asserts sentence order, a clickable marker with the cited text, and the disclaimer text (`answer.spec.ts::streams_cited_answer`).
- [ ] Given `unauth.spec.ts`, when the stub returns 401, then the signed-out screen is visible and a following request carries no token (`unauth.spec.ts::401_clears_session`).
- [ ] Given a deliberate break (a rendered `<script>` in a stub sentence), then `answer.spec.ts::no_script_injection` fails if the script executes, and passes on the current build.
- [ ] Given a CI run on a PR, then the job `frontend-e2e` is green and the Playwright report is uploaded on failure; `tests/ci/test_ci_workflow.py` passes with the `frontend-e2e` job expected.
- [ ] Given `E2E_BASE_URL`, then `npx playwright test --list` shows only `login.spec.ts` and `answer.spec.ts` and no stub starts.
