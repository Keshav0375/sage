---
key: "E3"
title: "Frontend: React app, separate from the backend"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "decision-logs.md#adr-042-identity-cognito-one-pool-with-tenant-claim", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":361,"id":7043433452,"node_id":"I_kwDOSfd6OM8AAAABo9JD7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/361"}
updated: "2026-12-27"
---
## Goal
Lane L-UI: the Vite + React 19 + TypeScript SPA (scaffolded from scratch in E3-T1) that signs a user in through Cognito managed login (Authorization-code + PKCE, tokens in memory), streams `POST /v1/chat` with a fetch-based SSE client (resume by `Last-Event-ID`, a new `Idempotency-Key` after a retryable error), renders sentence-gated answers with citation panels from sanitized markdown only, shows `degraded`, `refusal`, budget-used-up, busy, too-many-requests, input-too-long and general-error states with the disclaimer and licence footers, and is covered by Playwright specs.

## Scope
Tickets (see plan.md section 3):
- E3-T1 Scaffold Vite + React 19 + TS frontend (from scratch on the pruned master, with the `frontend` CI job)
- E3-T2 API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api
- E3-T3 Design system: tokens, base components, accessibility tests
- E3-T4 App shell: routes, layout, error boundary, config.json at run time
- E3-T5 Cognito managed login with PKCE, tokens in memory
- E3-T6 API client layer: token, error codes, retry rules, query cache
- E3-T7 fetch-based SSE client with sentence-gated rendering
- E3-T8 cited answer UI: sanitized markdown, citation panels
- E3-T9 `degraded` / `refusal` UI, disclaimer and licence footers
- E3-T10 Conversations: list, open, delete; feedback on an answer
- E3-T11 Frontend monitoring: errors, page speed, request id link to backend traces
- E3-T12 Frontend container and compose service
- E3-T13 Playwright specs: login, streamed cited answer, refusal, 401

Out of scope: S3/CloudFront deploy and Cognito app client (E7), the api and SSE producer (E2, E1), admin, escalation and quarantine screens (TBD in the arch, not planned).

## ADRs
ADR-041 (SPA on S3 + CloudFront), ADR-070 (the SPA calls the api through CloudFront only), ADR-042 (Cognito, one pool), ADR-044 (answer contract, SSE, sentence gating).

## Exit criteria
- A built env: login, ask, tokens stream sentence by sentence with citations. Proof: the E3-T13 login and answer specs, run by hand with `E2E_BASE_URL` against that env.
- An edge error body (413 `INPUT_TOO_LONG`, 404 `NOT_FOUND`, no `request_id`) and a body that cannot be read each show an error notice, not a blank or stuck screen.
- No token in localStorage, sessionStorage or cookies; no raw HTML from model text reaches the DOM.
- Playwright specs for login, streamed cited answer, refusal and 401 pass against the stub api and in CI.
