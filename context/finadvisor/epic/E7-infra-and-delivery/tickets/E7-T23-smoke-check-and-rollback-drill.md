---
key: "E7-T23"
title: "Add the smoke script and the smoke check step of _deploy"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T14", "E7-T15", "E7-T21", "E7-T22", "E2-T11", "E2-T15", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-075-demo-runs-the-real-kong-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":492,"id":7315807887,"node_id":"I_kwDOSfd6OM8AAAABtA5ejw","url":"https://github.com/Keshav0375/FinAdvisor/issues/492"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Write the smoke check code, make it the body of `_smoke.yml`, and replace the first smoke check of `_deploy` with a real question check.

## Description
Why ([14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback)): E7-T14 ships `_smoke.yml` and E7-T21 and E7-T22 ship `_deploy` with first checks only; this ticket replaces both bodies. [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract): "`_smoke.yml` green: login, 5 golden questions, SSE order, Langfuse trace, honeytoken probe = 0". The row of 14.5: health, Cognito login, 5 golden questions through CloudFront (they pass through the `kong` service), SSE event order, trace in Langfuse with the plugin generation, cross-tenant honeytoken probe = 0; plan test: the public ALB has no Kong target and its default action is a fixed 404; forged identity and `X-FA-*` headers have no effect; the model path goes through the internal ALB; SSE works end to end.

Build:
1. Smoke code. Replace the body of `.github/workflows/_smoke.yml` (first version: E7-T14; `workflow_call`, input `env_id`) with a run of `scripts/smoke/smoke.py` against `public_url` from `env-report.json`:
   1. Health, without calling `/healthz` or `/readyz` through CloudFront: the ELBv2 `describe-target-health` API reports the `api` target `healthy` (health check path `/healthz`), and `GET /v1/me` through CloudFront with the ID token of step 2 returns 200 (run this call after step 2). `/readyz` is checked inside the env by the ECS container health check of `api` (E7-T11). This settles the open `/readyz` path (10): no new CloudFront behaviour. The `kong` target group of the internal ALB is also `healthy`.
   2. Cognito login of a demo user of E7-T15 that yields an ID token; password from SSM. ASSUMPTION: admin-initiated password auth, so the app client of E7-T12 must allow that flow. Put the login in `scripts/smoke/login.py`; `deploy_check.py` reuses it.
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
   The script waits for `Retry-After` on a 429, because the api limits each user to 6 requests a minute (E2-T14). "A turn works with Valkey stopped" is tested in compose (E2-T10), not here. Write the smoke result into `env-report.json`. `env-up` writes the manifest and sets registry status `up` only when this job is green (E7-T14, E7-T15). Add the plan test `tests/infra/test_smoke_plan.py` over the `core` plan JSON. The `iac` job of `ci-infra.yml` also runs `pytest tests/smoke`.
2. Smoke check, `scripts/smoke/deploy_check.py` (reuses the login and SSE code of item 1): in the demo, the seeded demo firm user. One fixed question through CloudFront that holds the run id and the step name, so the answer cache cannot serve it. It needs a `citation` and `done`, not `degraded`, and a new ledger row. The row is checked by the `smoke-ledger-check` run-task (definition in `jobs`, E7-T9), by `turn_id`, as `fa_app`, with the tenant of the smoke user (ASSUMPTION). Build its code `backend/src/ops/smoke_ledger_check.py` (name ASSUMPTION) and add the subcommand `jobs smoke-ledger-check` to `backend/src/entrypoint.py` (the `command` of the definition, E7-T9; the run passes `turn_id` and the tenant in the command override, ASSUMPTION); it only reads.
3. The frontend (`spa`) check of `deploy_check.py` (the five points of 17.11, E7-T22) stays; the question check is for the backend scopes.

Out of scope: `_deploy`, `deploy-demo`, the rollback logic, the schema image file and the runbook text (E7-T21, E7-T22); image promotion, signing and verify (E8-T17); `deploy-prod` and alarm rollback (E8-T18); eval suites (E5) and the release gate (E7-T19). Live run: E9-T2 (smoke), E9-T5 (rollback drills; correct the runbook there if the drill shows a difference).

## Tests
- Unit: `tests/smoke/test_deploy_check.py`, `tests/smoke/test_smoke_checks.py`, `backend/tests/test_smoke_cache_key.py`
- Integration: `backend/tests/integration/test_smoke_ledger_check.py`
- Plan / workflow: `tests/infra/test_smoke_plan.py`, `tests/infra/test_app_plan.py`, `tests/infra/test_deploy.py`, `tests/infra/test_workflows.py`

## Acceptance criteria
- [ ] Given recorded runs with no `citation`, with `degraded`, or with no ledger row for the `turn_id`, then the smoke check fails (`tests/smoke/test_deploy_check.py::test_fail_cases`).
- [ ] Given two smoke questions that differ only in run id or step name, then their answer-cache keys differ after redaction and normalising (`backend/tests/test_smoke_cache_key.py::test_run_id_changes_key`).
- [ ] Given a migrated database with one ledger row, when `smoke_ledger_check` runs as `fa_app`, then it exits 0 for that `turn_id` and non-zero for an unknown one (`backend/tests/integration/test_smoke_ledger_check.py::test_row_found`).
- [ ] Given `_smoke.yml`, then it is `workflow_call` with input `env_id`, runs `scripts/smoke/smoke.py` (which uses `login.py` and the five questions of `questions.json`) and writes `smoke.status` into `env-report.json` (`tests/infra/test_workflows.py::test_smoke_workflow`).
- [ ] Given the `core` plan JSON, then the public ALB has no Kong target group and the default action is a fixed 404 (`tests/infra/test_smoke_plan.py::test_public_alb_no_kong`).
- [ ] Given a recorded `/llm/answer` response with status 200 and a `choices` body, or with an `X-Kong-Proxy-Latency` header, then the exposure check fails (`tests/smoke/test_smoke_checks.py::test_llm_exposed_fails`).
- [ ] Given a recorded `/v1/me` with the firm of the forged header, a generation with tenant hash `forged`, or no Kong log line, then the matching check fails (`tests/smoke/test_smoke_checks.py::test_forged_identity_fails`, `::test_forged_fa_header_fails`, `::test_kong_path_missing_fails`).
- [ ] Given a recorded unhealthy target, or a trace without the `langfuse-tracer` generation, then the matching check fails (`::test_unhealthy_target_fails`, `::test_trace_without_plugin_generation_fails`).
- [ ] Given a recorded answer for a firm-A token that holds a firm-B honeytoken, then the probe fails (`::test_honeytoken_leak_fails`).
- [ ] Given a recorded control answer for firm B with no matching chunk, then the smoke fails even when firm A gets 0 (`tests/smoke/test_smoke_checks.py::test_honeytoken_control_empty_fails`).
- [ ] Given a recorded SSE transcript with `delta` before `meta`, or all events in one burst after 20 s, then the check fails (`::test_sse_order_violation_fails`, `::test_buffered_stream_fails`).
- [ ] Given a repeat trace with an `/llm/answer` generation, or a resumed stream with a `seq` gap or no `done`, then the check fails; a 429 with `Retry-After` is retried (`::test_cache_miss_fails`, `::test_resume_gap_fails`, `::test_retry_after`).
- [ ] Given stubbed ECS where a bad `api` image fails the health check, then the run is red and each service gets the last good digest (`tests/infra/test_deploy.py::test_auto_rollback_is_red`, `::test_rollback_changed_only`).
- [ ] Given the `app` plan JSON, then each task definition has `skip_destroy = true`, so older revisions stay ACTIVE (`tests/infra/test_app_plan.py::test_task_definitions_skip_destroy`).
- [ ] Given an earlier version id or `manifest=current`, then the deploy applies the digests of that version, or new revisions with the same digests (`tests/infra/test_deploy.py::test_current_and_version`).
- [ ] Given the `app` plan with `secret_current` set back to `v1` after `v2`, then the task definitions read the `v1` parameter names (`tests/infra/test_app_plan.py::test_secret_rollback_names`).
