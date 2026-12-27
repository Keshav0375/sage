---
key: "E7-T18"
title: "Release and rollback: tagged release, task-definition rollback"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T11", "E7-T12", "E7-T16"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":371,"id":7043450078,"node_id":"I_kwDOSfd6OM8AAAABo9KE3g","url":"https://github.com/Keshav0375/FinAdvisor/issues/371"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add a tagged-release workflow and a rollback workflow that redeploys the previous image digest through `60-backend`.

## Description
Why (14.8): "Code (api, worker, SPA, Kong config): merge to main, then a fresh `env-up` builds the sha; there is no in-place deploy to a long-lived env. Rollback: redeploy the previous sha via `60-backend` with the old image digest, or destroy and rebuild." A demo env is "certified" only when `80-smoke` and the release gate are green.

Build:
1. `.github/workflows/release.yml`: on `v*` tag push or dispatch, resolves the sha, checks that ECR holds `fa-api` and `fa-kong` for it, creates a GitHub release whose notes list the image digests and the last smoke and release-gate verdicts read from `evals/` in the bootstrap bucket (or "not run").
2. `.github/workflows/rollback.yml` (dispatch, inputs `env_id`, `to_sha`): looks up the digests of `to_sha` in ECR, calls `60-backend` with them, waits until the ALB target health is `healthy` (AWS API) and `GET /v1/me` with the ID token of the seeded smoke user (as in E7-T15 step 2, Cognito login) answers 200 through CloudFront, and re-runs `80-smoke`. Fails before changing anything if the sha has no images.
3. A short `docs/release.md` stating the table of 14.8 (what rolls back how).

Out of scope: the release gate itself (E7-T16), schema rollback (rebuild from the previous sha, per 14.8).

## Acceptance criteria
- [ ] Given a tag `v0.0.0-test` on a sha with images, when `release` runs, then a release is created listing both digests (run link in the PR); given a sha without images, then it fails and creates no release (`tests/infra/test_release.py::test_missing_image_fails`).
- [ ] Given a built env running sha B, when `rollback` runs with `to_sha=A`, then the ECS service runs the task definition with A's digests, the ALB target health is `healthy`, `GET /v1/me` with the ID token of the seeded smoke user (E7-T15 step 2) answers 200 through CloudFront and `80-smoke` is green (run link in the PR).
- [ ] Given `rollback` with an unknown sha, then it exits non-zero before any `terraform apply` (`test_release.py::test_rollback_unknown_sha_noop`).
