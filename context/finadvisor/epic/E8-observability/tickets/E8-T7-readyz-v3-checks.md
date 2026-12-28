---
key: "E8-T7"
title: "readyz v3 checks: RLS, pgvector, keys, verifier, JWKS"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E1-T3", "E1-T4", "E1-T5"]
arch_refs: ["deep-dive/09-observability.md#96-health", "deep-dive/09-observability.md#910-done-checks", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/10-open-questions.md#102-unverified-facts-carried-from-proposal-b-unconfirmed", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48"]
issue: {"repo":"Keshav0375/FinAdvisor","number":432,"id":7043510067,"node_id":"I_kwDOSfd6OM8AAAABo9NvMw","url":"https://github.com/Keshav0375/FinAdvisor/issues/432"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Make `/readyz` assert the v3 dependencies (9.6), stay red during an erasure replay, ignore Valkey, and leave `/healthz` as plain liveness for the public ALB.

## Description
Why: "`/healthz` (liveness), `/readyz` (DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, `KONG_LLM_API_KEY` set, verifier initialised, JWKS loaded). No provider key check (the `api` has none) and no live model call. The public ALB checks the `api` with `/healthz`" (9.6).

Nothing calls `/healthz` or `/readyz` through CloudFront and no CloudFront behaviour is added for them: `/readyz` is read inside the env by the ECS container health check of `api` (E7-T11), and `80-smoke` reads the ALB target health and calls a `/v1/*` route (E7-T23).

Extend the kept `backend/src/api/probes.py` (E0-T5). It already has `/healthz` (liveness, no DB), `/readyz` with the `db` and `models` checks, the `ReadinessCache` (TTL `READINESS_CACHE_TTL_S`, default 5 s) and the response shape `{"status":"ready"|"not_ready","checks":{name:"ok"|"fail"}}` with status 200/503. Keep that shape and the two existing checks (ASSUMPTION: the kept probe contract and `tests/compose/check_compose.sh` win over the `{"ok":true}` shape in the original wording); add these checks to the same `probe()` dict:
1. `/healthz`: unchanged, returns 200 without touching the DB.
2. `/readyz` new checks, named `rls_forced`, `roles`, `pgvector`, `kong_llm_api_key`, `verifier`, `jwks` (503 body lists check names only, no secrets, no values): (a) the existing DB `SELECT 1`; (b) `roles`: the app roles from E1-T3 have the expected flags (`NOBYPASSRLS`, not superuser); `rls_forced`: every tenant table has `relrowsecurity` and `relforcerowsecurity` true; (c) `pgvector`: `SELECT extversion FROM pg_extension WHERE extname='vector'` >= 0.8; (d) `kong_llm_api_key`: `Settings.kong_llm_api_key` (`KONG_LLM_API_KEY`, added in E2) non-empty (presence only, no call to Kong or a provider); (e) `verifier`: verifier initialised flag set by E6; (f) `jwks`: JWKS cache loaded (E1-T4 flag). Checks that depend on later tickets read a registry flag and report failed until registered; `erasure_replay` is the one exception (below). (g) `erasure_replay`: 9.6 says `/readyz` "stays red while an erasure replay runs after a restore". The check calls one function `replay_running()`; E8-T8 (prod) supplies the real one, because the replay is a separate run-task. Until then it returns false, so the demo is `ok`. ASSUMPTION: the arch does not say where the running mark is stored; E8-T8 decides it. If the read fails, the check fails.
2a. `/readyz` does not check Valkey (9.6, 4.13): no Valkey check in `probe()`, and a stopped Valkey keeps it 200.
3. Reuse the kept `ReadinessCache` (5 s); do not add a second cache.

Out of scope: ALB target group config and smoke job (E7), the verifier and JWKS code (E6, E1).

Live run: E9-T3.

## Tests
- Unit: `backend/tests/api/test_readyz.py`; kept and must still pass: `backend/tests/test_probes.py`
- Integration: `backend/tests/api/test_readyz.py`, Postgres container (`test_force_rls_asserted`, `test_bypassrls_role`); kept and must still pass: `backend/tests/test_probes_integration.py`

## Acceptance criteria
- [ ] Given a DB where one tenant table lacks FORCE RLS, when `/readyz` is called, then 503 and the body names `rls_forced` without table contents (`backend/tests/api/test_readyz.py::test_force_rls_asserted`, Postgres container).
- [ ] Given a role with BYPASSRLS, when `/readyz` is called, then 503 naming `roles` (`backend/tests/api/test_readyz.py::test_bypassrls_role`, Postgres container).
- [ ] Given pgvector 0.7.4 (stubbed), then 503 naming `pgvector`; given 0.8.0 it passes that check (`test_readyz.py::test_pgvector_min`).
- [ ] Given an empty `KONG_LLM_API_KEY`, then 503 naming `kong_llm_api_key`; the response body never contains key values (`test_readyz.py::test_keys_presence_only`).
- [ ] Given no `OPENAI_API_KEY` and an HTTP transport that raises on any outbound call, then `/readyz` still returns 200 with every check `ok` (`test_readyz.py::test_no_provider_call`).
- [ ] Given all checks pass (`test_readyz.py::test_all_ok`), then 200 with every check `ok` (`db`, `models` and the seven new names); `/healthz` returns 200 even when the DB is down (`test_readyz.py::test_healthz_independent`).
- [ ] Given `VALKEY_URL` points to a closed port, then `/readyz` is 200 and no check names Valkey (`test_readyz.py::test_valkey_ignored`).
- [ ] Given `replay_running()` returns true, then 503 naming `erasure_replay`; false gives `ok` (`test_readyz.py::test_red_during_erasure_replay`).
- [ ] Given two calls within 5 s, then the DB check runs once (`test_readyz.py::test_result_cached`), and the kept `backend/tests/test_probes.py` (for example `test_healthz_touches_no_dependency`) and `backend/tests/test_probes_integration.py` (all its tests) still pass (the new checks are stubbed ok in them).
