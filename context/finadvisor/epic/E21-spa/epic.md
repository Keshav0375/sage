---
key: "E21"
title: "SPA: login, streamed cited answer, Playwright"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "decision-logs.md#adr-042", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":361,"id":7043433452,"node_id":"I_kwDOSfd6OM8AAAABo9JD7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/361"}
updated: "2026-12-15"
---
## Goal
Lane L-UI: the Vite + React 19 + TypeScript SPA (scaffold done in E8-T1) that signs a user in through Cognito managed login (Authorization-code + PKCE, tokens in memory), streams `POST /v1/chat` with a fetch-based SSE client, renders sentence-gated answers with citation panels from sanitized markdown only, shows `degraded` and `refusal` states with the disclaimer and licence footers, and is covered by Playwright specs.

## Scope
Tickets (see plan.md section 3):
- E8-T1 Vite + React 19 + TS scaffold (done, moved from v2 E8)
- E21-T1 Cognito managed login with PKCE, tokens in memory
- E21-T2 fetch-based SSE client with sentence-gated rendering
- E21-T3 cited answer UI: sanitized markdown, citation panels
- E21-T4 `degraded` / `refusal` UI, disclaimer and licence footers
- E21-T5 Playwright specs: login, streamed cited answer, refusal, 401

Out of scope: S3/CloudFront deploy and Cognito app client (E14), the api and SSE producer (E15, E16), admin, escalation and quarantine screens (TBD in the arch, not planned).

## ADRs
ADR-041 (edge, SPA on S3 + CloudFront), ADR-042 (Cognito, one pool), ADR-044 (answer contract, SSE, sentence gating).

## Exit criteria
- A built env: login, ask, tokens stream sentence by sentence with citations, logout (phase 1 smoke, E14-T11).
- No token in localStorage, sessionStorage or cookies; no raw HTML from model text reaches the DOM.
- Playwright specs for login, streamed cited answer, refusal and 401 pass against the stub api and in CI.
