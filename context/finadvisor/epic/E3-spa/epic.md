---
key: "E3"
title: "SPA: login, streamed cited answer, Playwright"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "decision-logs.md#adr-042-identity-cognito-one-pool-with-tenant-claim", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":361,"id":7043433452,"node_id":"I_kwDOSfd6OM8AAAABo9JD7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/361"}
updated: "2026-12-26"
---
## Goal
Lane L-UI: the Vite + React 19 + TypeScript SPA (scaffolded from scratch in E3-T6) that signs a user in through Cognito managed login (Authorization-code + PKCE, tokens in memory), streams `POST /v1/chat` with a fetch-based SSE client (resume by `Last-Event-ID`, a new `Idempotency-Key` after a retryable error), renders sentence-gated answers with citation panels from sanitized markdown only, shows `degraded`, `refusal`, budget-used-up, busy and too-many-requests states with the disclaimer and licence footers, and is covered by Playwright specs.

## Scope
Tickets (see plan.md section 3):
- E3-T6 Scaffold Vite + React 19 + TS frontend (from scratch on the pruned master, with the `frontend` CI job and trivy frontend scan)
- E3-T1 Cognito managed login with PKCE, tokens in memory
- E3-T2 fetch-based SSE client with sentence-gated rendering
- E3-T3 cited answer UI: sanitized markdown, citation panels
- E3-T4 `degraded` / `refusal` UI, disclaimer and licence footers
- E3-T5 Playwright specs: login, streamed cited answer, refusal, 401

Out of scope: S3/CloudFront deploy and Cognito app client (E7), the api and SSE producer (E2, E1), admin, escalation and quarantine screens (TBD in the arch, not planned).

## ADRs
ADR-041 (edge, SPA on S3 + CloudFront), ADR-042 (Cognito, one pool), ADR-044 (answer contract, SSE, sentence gating).

## Exit criteria
- A built env: login, ask, tokens stream sentence by sentence with citations, logout (phase 1 smoke, E7-T11).
- No token in localStorage, sessionStorage or cookies; no raw HTML from model text reaches the DOM.
- Playwright specs for login, streamed cited answer, refusal and 401 pass against the stub api and in CI.

## Re-plan 2026-12-20 (pruned master)
- E3-T6: retitled "Scaffold Vite + React 19 + TS frontend", status back to todo (v2 frontend deleted by E0-T16). Now builds `frontend/` from scratch, adds the `frontend` CI job, the trivy frontend image scan and `frontend` in master's required checks. Stays M (scope equals the old ticket plus CI). depends_on E0-T16.
- E3-T2: depends_on adds E3-T6 (zustand, eventsource-parse now added by the scaffold). E3-T3: text only (react-markdown added by E3-T6).
- No ticket grew.
