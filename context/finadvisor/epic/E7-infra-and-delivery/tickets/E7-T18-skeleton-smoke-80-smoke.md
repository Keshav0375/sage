---
key: "E7-T18"
title: "Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate)"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E7-T14", "E7-T16", "E2-T9", "E1-T4", "E4-T2", "E5-T2", "E6-T1", "E6-T2", "E3-T2", "E3-T4", "E0-T8", "E7-T17", "E2-T14"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/09-observability.md#96-health", "deep-dive/10-open-questions.md#103-open-after-e1", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-053-build-order-walking-skeleton-and-lanes"]
issue: {"repo":"Keshav0375/FinAdvisor","number":436,"id":7043515703,"node_id":"I_kwDOSfd6OM8AAAABo9OFNw","url":"https://github.com/Keshav0375/FinAdvisor/issues/436"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Write the `80-smoke` workflow and run the phase 1 gate: a built env passes login, a streamed cited answer, a Langfuse trace and the edge checks, then is destroyed with sweep = 0.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)): "`80-smoke` | health, Cognito login, 5 golden questions through CloudFront (they pass through the `kong` service), SSE event order, trace in Langfuse with the plugin generation, cross-tenant honeytoken probe = 0; plan test: the public ALB has no Kong target and its default action is a fixed 404; forged identity and `X-FA-*` headers have no effect; the model path goes through the internal ALB; SSE works end to end". Phase 1 gate (plan.md): "E7-T18 smoke green on a built env, then destroyed with sweep = 0".

Replace the body of `.github/workflows/80-smoke.yml` (E7-T13; `workflow_call` and dispatch, input `env_id`) with a run of `scripts/smoke/smoke.py` against `public_url` from `env-report.json`:
1. Health, without calling `/healthz` or `/readyz` through CloudFront: the ELBv2 `describe-target-health` API reports the `api` target `healthy` (health check path `/healthz`), and `GET /v1/me` through CloudFront with the ID token of step 2 returns 200 (run this call after step 2). `/readyz` is checked inside the env by the ECS container health check of `api` (E7-T11). This settles the open `/readyz` path (10): no new CloudFront behaviour. The `kong` target group of the internal ALB is also `healthy`.
2. Cognito login of a demo user of E7-T14 that yields an ID token; password from SSM. ASSUMPTION: admin-initiated password auth, so the app client of E7-T12 must allow that flow. Put the login in `scripts/smoke/login.py`; E7-T22 reuses it.
3. Five golden questions to `POST /v1/chat` with an `Idempotency-Key`; they come from the committed file `scripts/smoke/questions.json`; for each, SSE events arrive in order `meta`, `status`, `delta`, `citation`, `done` (12.8 contract), and the first `delta` arrives incrementally (not at stream end).
4. The Langfuse trace for one turn exists (query the Langfuse API by trace id from `meta`) and contains the generation exported by the Kong plugin `langfuse-tracer` (the api emits none).
5. Cross-tenant honeytoken probe. Positive control first: a firm-B token asking for its own honeytoken gets at least 1 matching chunk. Then a firm-A token asking for it gets 0. The smoke fails when the control is empty.
6. Edge checks:
   - `/llm/*`: `POST /llm/answer` through CloudFront returns no 2xx model answer (no `choices`, no SSE `data:` chunk) and no Kong header (`X-Kong-*`, or `kong` in `Server` or `Via`).
   - Forged identity: a firm-A token with `X-Tenant-Id`, `X-User-Id` and `X-Forwarded-User` of firm B gets firm A from `GET /v1/me`.
   - Forged `X-FA-*`: a turn sent with `X-FA-Tenant-Hash: forged` shows a Langfuse generation whose tenant hash is not `forged`.
   - Internal ALB: the `api` task definition has `KONG_LLM_BASE_URL` with the internal ALB name, and the `kong` log group has a `/llm/answer` line in the time of this run. In the sidecar fallback ([ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path)) the URL is localhost and this check says so in the report.
7. Repeated question hits the cache: send golden question 1 again (new `Idempotency-Key`, no `conversation_id`, because the cache is only for a turn without history). It ends `done` with the same citations, and its Langfuse trace has no `/llm/answer` generation (12.6; ASSUMPTION: this is how the smoke sees a hit). The first answer must not be degraded or refused, else it is not cached.
8. Resume works: send one new question, close the connection after the first `delta`, then `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`. The events continue with consecutive `seq` and end with `done`.
The script waits for `Retry-After` on a 429, because the api limits each user to 6 requests a minute (E2-T12).
"A turn works with Valkey stopped" is tested in compose (E2-T8), not here on Fargate. No prod work is needed for this gate.
Write the smoke result into `env-report.json`. `env-up` writes the manifest and sets registry status `up` only when this job is green (E7-T13, E7-T14).
Plan test `tests/infra/test_smoke_plan.py` over the `core` plan JSON: the public ALB has no Kong target group and its listener default action is a fixed 404. The `iac` job also runs `pytest tests/smoke`.
Then perform the gate run: `env-up` (corpus=skeleton) -> `80-smoke` -> `env-down` + `sweep`, with the build and destroy durations recorded. If destroy is over 25 min, apply the fallback of E7-T16 and run the gate again.

Out of scope: eval suites (E5), release gate (E7-T19).

## Acceptance criteria
- [ ] Given a built env, when `gh workflow run 80-smoke.yml -f env_id=<id>`, then all eight checks pass and `env-report.json` has `smoke.status="green"` (run link in the PR).
- [ ] Given the `core` plan JSON, then the public ALB has no Kong target group and the default action is a fixed 404 (`tests/infra/test_smoke_plan.py::test_public_alb_no_kong`).
- [ ] Given a recorded `/llm/answer` response with status 200 and a `choices` body, or with an `X-Kong-Proxy-Latency` header, then the exposure check fails (`tests/smoke/test_smoke_checks.py::test_llm_exposed_fails`).
- [ ] Given a recorded `/v1/me` with the firm of the forged header, a generation with tenant hash `forged`, or no Kong log line, then the matching check fails (`tests/smoke/test_smoke_checks.py::test_forged_identity_fails`, `::test_forged_fa_header_fails`, `::test_kong_path_missing_fails`).
- [ ] Given a recorded unhealthy target, or a trace without the `langfuse-tracer` generation, then the matching check fails (`::test_unhealthy_target_fails`, `::test_trace_without_plugin_generation_fails`).
- [ ] Given a recorded answer for a firm-A token that holds a firm-B honeytoken, then the probe fails (`::test_honeytoken_leak_fails`).
- [ ] Given a recorded SSE transcript with `delta` before `meta`, or all events in one burst after 20 s, then the check fails (`::test_sse_order_violation_fails`, `::test_buffered_stream_fails`).
- [ ] Given a repeat trace with an `/llm/answer` generation, or a resumed stream with a `seq` gap or no `done`, then the check fails; a 429 with `Retry-After` is retried (`::test_cache_miss_fails`, `::test_resume_gap_fails`, `::test_retry_after`).
- [ ] Given the full gate run (`env-up.yml`, `80-smoke.yml`, `env-down.yml`), then `env-report.json` shows <= 60 min to green smoke (bootstrap excluded), `down-report.json` shows <= 25 min, and `sweep-report.json` shows 0 env-tagged and 0 untagged billable resources.
- [ ] Given that run, then the measured timings, also the extra time of the `kong` service and internal ALB (ESTIMATE 3-5 min), are written in the PR and sent to sage as an ADR-052 addendum (the sage PR link is in the PR).
- [ ] Given a recorded control answer for firm B with no matching chunk, then the smoke fails even when firm A gets 0 (`tests/smoke/test_smoke_checks.py::test_honeytoken_control_empty_fails`).
