---
key: "E3-T13"
title: "Playwright: login, streamed answer, refusal, 401, history, accessibility"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T5", "E3-T9", "E3-T10", "E3-T12"]
arch_refs: ["deep-dive/17-frontend.md#1714-tests-and-coverage", "deep-dive/17-frontend.md#178-design-system-and-accessibility", "deep-dive/17-frontend.md#1713-local-container-and-compose", "deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":438,"id":7043517706,"node_id":"I_kwDOSfd6OM8AAAABo9ONCg","url":"https://github.com/Keshav0375/FinAdvisor/issues/438"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Playwright specs drive the frontend container against the mock api for login, a streamed cited answer, a refusal, a 401, history and accessibility, and run in CI.

## Description
Why: the stack lists "Tests: vitest, Playwright" (4.4, ADR-052). 17.14: "login, streamed answer, refusal, 401, history, accessibility, against the container and the mock api". Specs run without AWS or live model calls. The server is `frontend/mock-api` (mock api and mock login; no second stub). It picks delays and errors by the question text, and sends `: ping` and `id:` values.

Build in `frontend/e2e/` with `playwright.config.ts` (Chromium only; `webServer` starts the E3-T12 image with `API_UPSTREAM` on the mock api):
1. `login.spec.ts`: click sign in, land back signed in with the display name; no token in localStorage, sessionStorage or cookies.
2. `answer.spec.ts`: ask, see the steps appear and close to one line, open them again, see sentences appear one by one, markers numbered, click a marker and see the cited text, disclaimer and licence footer visible, no CSP violation in the console. It also holds `no_script_injection`.
3. `refusal.spec.ts`: `refusal NO_FIRM_DOCUMENTATION`: refusal copy, no answer text.
4. `unauth.spec.ts`: `/v1/chat` returns 401 `UNAUTHENTICATED` (also after the one refresh): session cleared, signed-out screen.
5. `history.spec.ts`: list, open, score, delete.
6. `a11y.spec.ts`: `@axe-core/playwright` on each screen (login, chat, conversation, panel open, not found).
7. `layout.spec.ts`: at 320 px wide there is no sideways scroll, the "Conversations" button opens the list, and the question box is visible; at 1280 px the list is at the side. With slow mock replies the skeleton shows, then the data (17.3).

Second mode: with `E2E_BASE_URL` set, no server starts, only `login.spec.ts` and `answer.spec.ts` run, and login uses `E2E_USERNAME` and `E2E_PASSWORD` (ASSUMPTION). Run by hand, not in CI. In this mode the question is `E2E_QUESTION` (ASSUMPTION; default a question that the first firm's documents answer) and `no_script_injection` is skipped.

CI: job `frontend-e2e` in `ci-frontend.yml` runs `npx playwright install --with-deps chromium` and `npm run e2e`, and uploads the Playwright report on failure. `frontend-gate` needs it.

Keyboard check by hand (17.8): sign in, ask, open and close a source (focus returns to the marker), delete a conversation. Write the result in the PR.

Out of scope: live-env tests in CI, visual regression, the injection and PII sets (E5/E6).
Live run: E9-T1 (real api, local), E9-T2 (AWS).

## Tests
- Unit: none; this ticket adds browser specs only.
- Integration: none other than the specs below (container plus mock api).
- Frontend: `frontend/e2e/login.spec.ts`, `answer.spec.ts`, `refusal.spec.ts`, `unauth.spec.ts`, `history.spec.ts`, `a11y.spec.ts`, `layout.spec.ts`
- Plan / workflow: `tests/ci/test_workflow_rules.py`

## Acceptance criteria
- [ ] Given `npm run e2e` in `frontend/` on a clean checkout, then all seven spec files pass with 0 failures (exit 0).
- [ ] `login.spec.ts::login_shows_name_and_stores_no_token` passes.
- [ ] `answer.spec.ts::streams_cited_answer` asserts the step list, sentence order, a clickable marker with the cited text, the disclaimer and the licence footer.
- [ ] Given a rendered `<script>` in a mock sentence, `answer.spec.ts::no_script_injection` fails if the script runs, and passes on the current build.
- [ ] `refusal.spec.ts::refusal_shows_no_answer` passes.
- [ ] Given a 401, the signed-out screen shows and a following request carries no token (`unauth.spec.ts::401_clears_session`).
- [ ] `history.spec.ts::list_open_score_delete` passes.
- [ ] `layout.spec.ts::small_and_wide_screen` and `::skeleton_then_data` pass.
- [ ] `a11y.spec.ts::no_axe_violations` finds no WCAG 2.2 AA violation on each screen.
- [ ] Given `E2E_BASE_URL`, `npx playwright test --list` shows only `login.spec.ts` and `answer.spec.ts` and no server starts.
- [ ] `frontend-gate` needs `frontend-e2e` (`tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`); the job is green on the PR and uploads the report on failure.
