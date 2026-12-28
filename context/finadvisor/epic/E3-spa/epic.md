---
key: "E3"
title: "Frontend: React app, separate from the backend"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1", "E2"]
arch_refs: ["deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/17-frontend.md#1714-tests-and-coverage", "deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "decision-logs.md#adr-042-identity-cognito-one-pool-with-tenant-claim", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":361,"id":7043433452,"node_id":"I_kwDOSfd6OM8AAAABo9JD7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/361"}
updated: "2026-12-27"
---
## Goal
Lane L-UI. The frontend is its own system (ADR-078): a Vite + React 19 + TypeScript app in `frontend/`, separate from `backend/`. They talk only through the HTTP contract in `docs/contracts` (REST and SSE on `/v1/*`). The user signs in with Cognito (code + PKCE, tokens in memory), asks, reads sentence-gated cited answers, sees refusal, degraded and error states, and manages their conversations. Each side has its own tests, CI, release and rollback.

## Scope
Tickets in build order:
- E3-T1 Scaffold the React app with modules, import rules, coverage and its own CI job
- E3-T2 API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api
- E3-T3 Design system: tokens, base components, accessibility tests
- E3-T4 App shell: routes, layout, error boundary, config.json at run time
- E3-T5 Cognito login with PKCE, tokens in memory
- E3-T6 API client layer: token, error codes, retry rules, query cache
- E3-T7 SSE client with sentence-gated rendering
- E3-T8 Cited answer UI: sanitized markdown, citation panels
- E3-T9 Degraded, refusal and error UI, footers
- E3-T10 Conversations: list, open, delete; feedback on an answer
- E3-T11 Frontend monitoring: errors, page speed, request id link to backend traces
- E3-T12 Frontend container and compose service
- E3-T13 Playwright: login, streamed answer, refusal, 401, history, accessibility

Out of scope: S3 and CloudFront deploy, `deploy-frontend.yml` and the Cognito app client (E7); the SSE producer and the conversation routes (E2); admin, escalation and quarantine screens (no api routes in the arch).

## Module rules (17.2)
- `src/app` (start, routes, providers), `src/features/<name>` (auth, chat, citations, conversations, feedback), `src/shared` (api, config, ui, lib, monitoring).
- Imports go one way: `app` -> `features` -> `shared`.
- A feature never imports another feature. `app` puts them together.
- `app` imports a feature only through its `index.ts`.
- Imports across folders use `@/`; relative imports stay inside one feature.
- Server data is only in the query cache. Stream state is only in `chat`. There is no global store.
- ESLint enforces the rules in CI. A test proves that each rule fails on a bad example.

## Workflows
| Workflow file | What starts it | What it does | Ticket |
|---|---|---|---|
| `ci-frontend.yml` (gate `frontend-gate`) | PR, push | lint, types, module borders, unit, integration with the mock api, coverage, build | E3-T1 |
| `ci-frontend.yml` job `frontend-container` | PR, push | build the image and check it | E3-T12 |
| `ci-frontend.yml` job `frontend-e2e` | PR, push | Playwright | E3-T13 |
| `ci-backend.yml` job `backend-contract` | PR, push | export the contract, check for breaking changes; `frontend-static` checks the types | E3-T2 (file from E2-T3) |
| `ci-security.yml` | PR, push, weekly | npm audit and trivy | E2-T3 |
| `deploy-frontend.yml` | by hand, or called | deploys the frontend alone | E7 |

## ADRs
ADR-041 (SPA on S3 + CloudFront), ADR-042 (Cognito, one pool), ADR-044 (answer contract, SSE, sentence gating), ADR-070 (the SPA calls the api through CloudFront only), ADR-078 (frontend and backend are two systems), ADR-079 (one workflow for one job, merge rules).

## Exit criteria
No item needs AWS. The live login and answer check is in E9-T2.
- On the local stack: login, ask, sentences stream with citations (E3-T13 specs).
- The chat screen and the conversation list load lazily with skeletons, each data view has loading, empty, error and data states, and the layout works from 320 px wide (17.3; E3-T3, E3-T4, E3-T10, E3-T13).
- The screen follows [design-system.md](../../arch/design-system.md) (Claude style with a teal accent, ADR-080), a source opens as an exact quote as in NotebookLM, and each answer shows its real steps with time and counts (ADR-081; E2-T11, E2-T17, E3-T7, E3-T8, E3-T10).
- An edge error body (413 `INPUT_TOO_LONG`, 404 `NOT_FOUND`, no `request_id`) and a body that cannot be read each show an error notice, not a blank or stuck screen.
- No token in localStorage, sessionStorage or cookies; no raw HTML from model text reaches the DOM.
- All six Playwright specs pass in CI; `frontend-gate` is a required check.
- Coverage: 80% of lines, 90% of changed lines.
- A breaking contract change and types that are not current fail CI.
- The frontend container starts in compose next to the api.
