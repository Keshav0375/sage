---
key: "E2-T14"
title: "Add the api edge middleware: header strip, body limit, fuse, request id"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T9", "E2-T12"]
arch_refs: ["deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Replace the two request middlewares of the api with plain ASGI edge middleware.
It strips identity and `X-FA-*` headers and builds the `/llm` headers from scratch.
It adds a 16 KB body limit, a fuse per process and a check of the client `X-Request-Id`.
It takes over the `X-FA-*` strip test of the removed edge spike.
A forged-header test and a test that the E2-T9 ping still arrives prove it.
