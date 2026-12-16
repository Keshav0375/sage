---
key: "E14-T13"
title: "reindex-drill and erasure-drill workflows"
epic: "E14"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E14-T8", "E16-T10", "E17-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-052"]
issue: {"repo":"Keshav0375/FinAdvisor","number":404,"id":7043483111,"node_id":"I_kwDOSfd6OM8AAAABo9MF5w","url":"https://github.com/Keshav0375/FinAdvisor/issues/404"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Add two dispatch workflows that run the reindex and erasure drills as `ecs run-task` jobs on a built env and publish their proof.

## Description
Why (14.5 row 4): "`reindex-drill`, `erasure-drill` | env_id | blue/green flip and rollback; erase + probe + proof row (phase 4)." The erasure run-task role is "the worker grants plus S3 `DeleteObjectVersion` on the env buckets" (8.3).

Build `.github/workflows/reindex-drill.yml` and `erasure-drill.yml` (dispatch, input `env_id`; `env-admin` role): each runs `aws ecs run-task` of the api image with the commands E16-T10 (`reindex-drill`) and E17-T10 (`erasure-drill`) provide, using the erasure run-task role for the latter, waits for the exit code, and uploads the drill report JSON to the job summary and `evals/<run_id>/` in the bootstrap bucket. Terraform: add the erasure task definition and role to `core` if E14-T5 did not (task definitions for run-tasks live in `core`). Red job on a non-zero exit or a failed proof.

Out of scope: the drill code and proof logic (E16-T10, E17-T10).

## Acceptance criteria
- [ ] Given `actionlint`, then both workflows parse and each calls `ecs run-task` with the api image (`tests/infra/test_workflows.py::test_drill_workflows_shape`).
- [ ] Given a built env, when `reindex-drill` runs, then it exits green and the report shows the flip and the rollback (run link and report in the PR).
- [ ] Given a built env, when `erasure-drill` runs, then it exits green, the report shows 0 rows for the subject and 0 S3 keys containing the id (run link in the PR).
- [ ] Given the drill command exits non-zero, then the workflow job is red (stub-command unit test `test_workflows.py::test_drill_failure_is_red`).
