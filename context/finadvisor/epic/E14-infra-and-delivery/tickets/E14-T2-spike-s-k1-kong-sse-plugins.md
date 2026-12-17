---
key: "E14-T2"
title: "Spike S-K1: Kong 3.9.5 SSE no-buffer and unlicensed OSS plugins"
epic: "E14"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/10-open-questions.md#101-phase-0-spikes", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-edge-only-d22-r4", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-041"]
issue: {"repo":"Keshav0375/FinAdvisor","number":364,"id":7043443446,"node_id":"I_kwDOSfd6OM8AAAABo9Jq9g","url":"https://github.com/Keshav0375/FinAdvisor/issues/364"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Prove locally that `kong:3.9.5` streams SSE without buffering and that the four OSS plugins load without a licence, and record the fallback if not.

## Description
Why: "Which plugins load unlicensed is checked by spike S-K1 and `kong config parse` in CI" (8.6); S-K1 asks "Kong 3.9.5 SSE no-buffer; which OSS plugins load unlicensed (rate-limiting, request-size-limiting, correlation-id, request-transformer)", fallback "TBD (not in decision-v3)" (10.1).

Do (half a day, docker only, no AWS): run `kong:3.9.5` DB-less with a scratch `kong.yml` in front of a small SSE origin (event every 1 s plus `: ping`). Configure `request-transformer` (remove `X-Tenant-Id`, `X-User-Id`, `X-Role`), `rate-limiting` (local policy), `request-size-limiting` (16 KB), `correlation-id`, and the route flags `request_buffering=false`, `response_buffering=false`. Also try `pre-function` as the alternative to `request-transformer`. Measure per-event arrival at the client and whether Kong logs any licence error at startup.

Out of scope: the production image and `kong.yml` (E2-T5), ECS wiring (E14-T6).

## Acceptance criteria
- [ ] Given the spike, then `docs/spikes/S-K1.md` is committed with the exact image digest of `kong:3.9.5`, the plugin list that loaded and any that did not, and per-event arrival times through Kong (incremental yes/no).
- [ ] Given the note, then ADR-041 has an addendum with the measured result and, for any plugin that failed to load, the chosen replacement (`pre-function` or an in-app control) so E2-T5 has no TBD.
- [ ] Given the scratch config, when `docker run kong:3.9.5 kong config parse kong.yml` runs, then it exits 0 (command and output in the note).
