---
key: "E14-T11"
title: "Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate)"
epic: "E14"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E14-T8", "E14-T9", "E15-T4", "E16-T4", "E17-T2", "E18-T2", "E19-T1", "E19-T2", "E21-T1", "E21-T3", "E0-T8", "E9-T1"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-052", "decision-logs.md#adr-053"]
issue: {"repo":"Keshav0375/FinAdvisor","number":436,"id":7043515703,"node_id":"I_kwDOSfd6OM8AAAABo9OFNw","url":"https://github.com/Keshav0375/FinAdvisor/issues/436"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Write the `80-smoke` workflow and run the phase 1 gate: a built env passes login, a streamed cited answer and a Langfuse trace, then is destroyed with sweep = 0.

## Description
Why (14.5): "`80-smoke` | health, Cognito login, 5 golden questions through CloudFront, SSE event order, trace in Langfuse, cross-tenant honeytoken probe = 0." Phase 1 gate (plan.md): "E14-T11 smoke green on a built env, then destroyed with sweep = 0".

Build `.github/workflows/80-smoke.yml` (`workflow_call` and dispatch, input `env_id`) running `scripts/smoke/smoke.py` against `public_url` from `env-report.json`:
1. `/healthz` and `/readyz` return 200 through the public URL.
2. Cognito login of a seeded user (admin-initiated auth or hosted login via the test flow) yielding an ID token.
3. Five golden questions to `POST /v1/chat` with an `Idempotency-Key`; for each, SSE events arrive in order `meta`, `status`, `delta`, `citation`, `done` (12.8 contract), and the first `delta` arrives incrementally (not at stream end).
4. The Langfuse trace for one turn exists (query the Langfuse API by trace id from `meta`).
5. Cross-tenant honeytoken probe: a firm-A token asking for a firm-B honeytoken returns 0 matching chunks.
6. Sets registry status `up` and writes the smoke result into `env-report.json`.
Then perform the gate run: `env-up` (corpus=skeleton) -> `80-smoke` -> `env-down` + `sweep`, with the build and destroy durations recorded.

Out of scope: eval suites (E18), release gate (E18-T11).

## Acceptance criteria
- [ ] Given a built env, when `80-smoke` runs, then all six checks pass and `env-report.json` has `smoke.status="green"` (run link in the PR).
- [ ] Given a recorded SSE transcript with `delta` before `meta`, when `smoke.py` validates it, then it fails (`tests/smoke/test_smoke_checks.py::test_sse_order_violation_fails`); given a transcript where all events arrive in one burst after 20 s, then the incremental check fails (`::test_buffered_stream_fails`).
- [ ] Given the full gate run, then `env-up` from nothing to green smoke took <= 60 min (bootstrap excluded) and `env-down` + `sweep` took <= 25 min, both measured in the report.
- [ ] Given the gate run ends, then `sweep-report.json` shows 0 env-tagged and 0 untagged billable resources, and the measured timings are added to ADR-052 as an addendum.
