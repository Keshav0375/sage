---
key: "E20-T7"
title: "readyz v3 checks: RLS, pgvector, keys, verifier, JWKS"
epic: "E20"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E16-T3"]
arch_refs: ["deep-dive/09-observability.md#96-health", "deep-dive/09-observability.md#910-done-checks", "decision-logs.md#adr-051"]
issue: {"repo":"Keshav0375/FinAdvisor","number":432,"id":7043510067,"node_id":"I_kwDOSfd6OM8AAAABo9NvMw","url":"https://github.com/Keshav0375/FinAdvisor/issues/432"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Make `/readyz` assert the v3 dependencies and leave `/healthz` as plain liveness for the ALB.

## Description
Why: "`/healthz` (liveness), `/readyz` (DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, Voyage and Anthropic keys present, verifier initialised, JWKS loaded). ALB health check uses `/healthz`; `80-smoke` in `env-up` calls `/readyz` through CloudFront." (9.6).

Build in `backend/src/api/health.py`:
1. `/healthz`: returns 200 without touching the DB.
2. `/readyz`: runs checks, returns 200 `{"ok":true,"checks":{...}}` or 503 listing failed check names only (no secrets, no values): (a) DB `SELECT 1`; (b) the app roles from E16-T3 have the expected flags (`NOBYPASSRLS`, not superuser) and every tenant table has `relrowsecurity` and `relforcerowsecurity` true; (c) `SELECT extversion FROM pg_extension WHERE extname='vector'` >= 0.8; (d) `VOYAGE_API_KEY` and `ANTHROPIC_API_KEY` present (presence only, no call); (e) verifier initialised flag set by E19; (f) JWKS cache loaded (E16-T4 flag). Checks that depend on later tickets read a registry flag and report failed until registered.
3. Cache the result for 5 s so ALB or smoke polling does not load the DB.

Out of scope: ALB target group config and smoke job (E14), the verifier and JWKS code (E19, E16).

## Acceptance criteria
- [ ] Given a DB where one tenant table lacks FORCE RLS, when `/readyz` is called, then 503 and the body names `rls_forced` without table contents (`backend/tests/api/test_readyz.py::test_force_rls_asserted`, Postgres container).
- [ ] Given pgvector 0.7.4 (stubbed), then 503 naming `pgvector`; given 0.8.0 it passes that check (`test_readyz.py::test_pgvector_min`).
- [ ] Given `ANTHROPIC_API_KEY` unset, then 503 naming `anthropic_key`; the response body never contains key values (`test_readyz.py::test_keys_presence_only`).
- [ ] Given all checks pass, then 200 with all six check names true; `/healthz` returns 200 even when the DB is down (`test_readyz.py::test_healthz_independent`).
- [ ] Given two calls within 5 s, then the DB check runs once (`test_readyz.py::test_result_cached`).
