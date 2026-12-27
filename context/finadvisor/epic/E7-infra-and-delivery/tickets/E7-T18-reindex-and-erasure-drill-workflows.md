---
key: "E7-T18"
title: "reindex-drill and erasure-drill workflows"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T10", "E1-T10", "E7-T17"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":404,"id":7043483111,"node_id":"I_kwDOSfd6OM8AAAABo9MF5w","url":"https://github.com/Keshav0375/FinAdvisor/issues/404"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Add two dispatch workflows that run the reindex and erasure drills as `ecs run-task` jobs on a built env and publish their proof.

## Description
Why (14.5 row 4): "`reindex-drill`, `erasure-drill` | env_id | blue/green flip and rollback; erase + probe + proof row (phase 4)." The erasure run-task role is "the worker grants plus S3 `DeleteObjectVersion` on the env buckets" (8.3).

Build `.github/workflows/reindex-drill.yml` and `erasure-drill.yml` (dispatch, input `env_id`; `env-admin` role): each runs `aws ecs run-task` of the api image with the command `reindex-drill`, which this ticket owns and writes (build the next generation, flip, rollback, report; E1-T10 gives only the functions in `backend/src/retrieval/generations.py`), and the command `erasure-drill`, which E7-T17 provides, using the erasure run-task role for the latter, waits for the exit code, and uploads the drill report JSON to the job summary and `evals/<run_id>/` in the bootstrap bucket. Terraform: add the erasure task definition and role to `core` if E7-T5 did not (task definitions for run-tasks live in `core`). Red job on a non-zero exit or a failed proof.

Out of scope: the generation functions (E1-T10), the erasure drill code and proof logic (E7-T17).

From E1: for the reindex drill: run both `owner_sql` steps (`src/retrieval/generations.py`) first as `fa_owner`, each outside a transaction; activate the public tenant first; before `retire`, check that the build is complete (`activate` does not check this) and that no tenant at all uses the old generation (`retire` sees only the scoped and public tenants); `rollback` has no order guard; no test proves that `activate` is one transaction; no code builds the next generation yet. Open question: `owner_sql` needs a login as `fa_owner`, which today only the `migrate` run-task uses; how does the drill get it?

## Acceptance criteria
- [ ] Given `actionlint`, then both workflows parse and each calls `ecs run-task` with the api image (`tests/infra/test_workflows.py::test_drill_workflows_shape`).
- [ ] Given a built env, when `reindex-drill` runs, then it exits green and the report shows the flip and the rollback (run link and report in the PR).
- [ ] Given a built env, when `erasure-drill` runs, then it exits green, the report shows 0 rows for the subject and 0 S3 keys containing the id (run link in the PR).
- [ ] Given the drill command exits non-zero, then the workflow job is red (stub-command unit test `test_workflows.py::test_drill_failure_is_red`).
- [ ] Given a migrated test database, when the `reindex-drill` command runs, then it builds the next generation from the cache, activates the public tenant first, flips and rolls back; given a refused step, it exits non-zero (`backend/tests/integration/test_reindex_drill.py::test_reindex_drill_command`).
