---
key: "E7-T15"
title: "Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate)"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T11", "E7-T13", "E2-T9", "E1-T4", "E4-T2", "E5-T2", "E6-T1", "E6-T2", "E3-T2", "E3-T4", "E0-T8", "E7-T14", "E2-T14"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#96-health", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-053-build-order-walking-skeleton-and-lanes", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain"]
issue: {"repo":"Keshav0375/FinAdvisor","number":436,"id":7043515703,"node_id":"I_kwDOSfd6OM8AAAABo9OFNw","url":"https://github.com/Keshav0375/FinAdvisor/issues/436"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Write the `80-smoke` workflow and run the phase 1 gate: a built env passes login, a streamed cited answer, a Langfuse trace and the `/llm/*` exposure check, then is destroyed with sweep = 0.

## Description
Why (14.5): "`80-smoke` | env_id | health, Cognito login, 5 golden questions through CloudFront, SSE event order, trace in Langfuse with the plugin generation, cross-tenant honeytoken probe = 0". Phase 1 gate (plan.md): "E7-T15 smoke green on a built env, then destroyed with sweep = 0".

Build `.github/workflows/80-smoke.yml` (`workflow_call` and dispatch, input `env_id`) running `scripts/smoke/smoke.py` against `public_url` from `env-report.json`:
1. Health, without calling `/healthz` or `/readyz` through CloudFront: the ELBv2 `describe-target-health` API reports the app target `healthy` (health check path `/healthz`), and `GET /v1/me` through CloudFront with the ID token of step 2 returns 200 (run this call after step 2). `/readyz` is checked inside the env by the ECS container health check of `api` (E7-T9).
2. Cognito login of a seeded user (admin-initiated auth or hosted login via the test flow) yielding an ID token.
3. Five golden questions to `POST /v1/chat` with an `Idempotency-Key`; for each, SSE events arrive in order `meta`, `status`, `delta`, `citation`, `done` (12.8 contract), and the first `delta` arrives incrementally (not at stream end).
4. The Langfuse trace for one turn exists (query the Langfuse API by trace id from `meta`) and contains the generation exported by the Kong plugin `langfuse-tracer` (the api emits none).
5. Cross-tenant honeytoken probe: a firm-A token asking for a firm-B honeytoken returns 0 matching chunks.
6. `/llm/*` exposure: `POST /llm/answer` through CloudFront, once plain and once with a forged `X-Forwarded-For: 127.0.0.1`. Neither may return a 2xx model answer (a body with `choices` or SSE `data:` chunks), and neither may carry a Kong response header (any `X-Kong-*`, or `kong` in `Server` or `Via`).
7. Repeated question hits the cache: send golden question 1 again (new `Idempotency-Key`, no `conversation_id`, because the cache is only for a turn without history). It ends `done` with the same citations, and its Langfuse trace has no `/llm/answer` generation (12.6; ASSUMPTION: this is how the smoke sees a hit). The first answer must not be degraded or refused, else it is not cached.
8. Resume works: send one new question, close the connection after the first `delta`, then `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`. The events continue with consecutive `seq` and end with `done`.
The script waits for `Retry-After` on a 429, because the api limits each user to 6 requests a minute (E2-T12).
"A turn works with Valkey stopped" is tested in compose (E2-T8), not here on Fargate. No prod work is needed for this gate.
After the checks, set registry status `up` and write the smoke result into `env-report.json`.
Then perform the gate run: `env-up` (corpus=skeleton) -> `80-smoke` -> `env-down` + `sweep`, with the build and destroy durations recorded.

Out of scope: eval suites (E5), release gate (E7-T16).

## Acceptance criteria
- [ ] Given a built env, when `80-smoke` runs, then all eight checks pass and `env-report.json` has `smoke.status="green"` (run link in the PR).
- [ ] Given a recorded `/llm/answer` response with status 200 and a `choices` body, or one with an `X-Kong-Proxy-Latency` header, then the exposure check fails (`tests/smoke/test_smoke_checks.py::test_llm_exposed_fails`).
- [ ] Given a recorded unhealthy target, or a trace without the `langfuse-tracer` generation, then the matching check fails (`tests/smoke/test_smoke_checks.py::test_unhealthy_target_fails`, `::test_trace_without_plugin_generation_fails`).
- [ ] Given a recorded SSE transcript with `delta` before `meta`, when `smoke.py` validates it, then it fails (`tests/smoke/test_smoke_checks.py::test_sse_order_violation_fails`); given a transcript where all events arrive in one burst after 20 s, then the incremental check fails (`::test_buffered_stream_fails`).
- [ ] Given recorded runs where the repeat trace has an `/llm/answer` generation, or the resumed stream has a `seq` gap or no `done`, then the matching check fails; a recorded 429 with `Retry-After` is retried (`tests/smoke/test_smoke_checks.py::test_cache_miss_fails`, `::test_resume_gap_fails`, `::test_retry_after`).
- [ ] Given the full gate run, then `env-up` from nothing to green smoke took <= 60 min (bootstrap excluded) and `env-down` + `sweep` took <= 25 min, both measured in the report.
- [ ] Given the gate run ends, then `sweep-report.json` shows 0 env-tagged and 0 untagged billable resources, and the measured timings are added to ADR-052 as an addendum.
