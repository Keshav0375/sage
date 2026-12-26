---
key: "E7-T2"
title: "Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/10-open-questions.md#101-phase-0-spikes", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":364,"id":7043443446,"node_id":"I_kwDOSfd6OM8AAAABo9Jq9g","url":"https://github.com/Keshav0375/FinAdvisor/issues/364"}
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
Prove locally that `kong:3.9.5` streams edge SSE without buffering and that the four edge plugins load without a licence, and record the fallback if not.

## Description
Why: "Which plugins load unlicensed is checked by spike S-K1 and `kong config parse` in CI" (8.6). S-K1 has two parts. E2-T9 does the model part (`ai-proxy`, custom plugin) and creates `docs/spikes/S-K1.md`. This ticket does the edge part only and appends an edge section to that note.

Do (half a day, docker only, no AWS): run the same pinned `kong:3.9.5` digest as `kong/Dockerfile` (created by E2-T10), DB-less, with a scratch `kong.yml` in front of a small SSE origin (event every 1 s plus `: ping`). Configure `request-transformer` (remove `X-Tenant-Id`, `X-User-Id`, `X-Role`), `rate-limiting` on `POST /v1/chat` (`local` policy, `limit_by: service`, `minute: 600`: a fuse for each task; there is no per-user limit in Kong, the api limits per user after the token check, ADR-064), `request-size-limiting` (16 KB), `correlation-id`, and the route flags `request_buffering=false`, `response_buffering=false`. Also try `pre-function` as the alternative to `request-transformer`, including removal of every inbound header whose name starts with `X-FA-` (`request-transformer` removes listed names only). Measure per-event arrival at the client and whether Kong logs any licence error at startup.

Out of scope: `ai-proxy` and the other model-part items (E2-T9), the edge routes in `kong/` (E7-T15), ECS wiring (E7-T6).

## Acceptance criteria
- [ ] Given the spike, then `docs/spikes/S-K1.md` has an added edge section with the image digest (equal to the one in `kong/Dockerfile`; check with `grep sha256 kong/Dockerfile docs/spikes/S-K1.md`), the plugins that loaded and any that did not, and per-event arrival times through Kong (incremental yes/no). The model-part section is unchanged (`git diff docs/spikes/S-K1.md` shows additions only).
- [ ] Given the note, then ADR-041 has an addendum, carrying the words "S-K1 edge", with the measured edge result, the plugin chosen to strip `X-FA-*` and, for any plugin that failed to load, the replacement (`pre-function` or an in-app control), so E7-T15 has no open choice (`grep -n "S-K1 edge" context/finadvisor/arch/decision-logs.md` in the sage repo returns the addendum line).
- [ ] Given the scratch config with `limit_by: service`, `minute: 600`, when two requests with different `Authorization` headers are sent to `POST /v1/chat`, then `X-RateLimit-Limit-Minute` is 600 and `X-RateLimit-Remaining-Minute` falls across both (one shared counter); the two responses' headers are in the note.
- [ ] Given the scratch config (in the note), when `kong config parse kong.yml` runs in the pinned image, then it exits 0 (command and output in the note).
