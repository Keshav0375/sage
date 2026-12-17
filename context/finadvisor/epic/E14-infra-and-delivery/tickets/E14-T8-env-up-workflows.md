---
key: "E14-T8"
title: "env-up workflows 1a-1g: preflight to frontend and smoke hook"
epic: "E14"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E14-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "decision-logs.md#adr-052"]
issue: {"repo":"Keshav0375/FinAdvisor","number":370,"id":7043449079,"node_id":"I_kwDOSfd6OM8AAAABo9KA9w","url":"https://github.com/Keshav0375/FinAdvisor/issues/370"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Add the `env-up` umbrella dispatch workflow and its reusable jobs 10-preflight to 70-frontend that build a full environment from nothing and register it with a TTL.

## Description
Why (14.5): "Order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report ... `env-up` (umbrella, calls 1a-1g) | inputs env_id, ttl_hours (10), corpus (`skeleton`/`full`), eval_suite (`none`/`smoke`), llm_mode (`live`/`replay`), keep_on_fail | builds and registers the env, arms the TTL; on any job failure runs `env-down` unless `keep_on_fail`."

Build in `.github/workflows/` (each file `workflow_call` and `workflow_dispatch`, GitHub-hosted runner, OIDC with the `env-admin` role, actions pinned by SHA):
1. `env-up.yml` umbrella with the inputs above; writes `registry/<env_id>.json` (`created_at`, `ttl_hours`, `status` building -> up) to the bootstrap bucket; final job `if: failure() && !inputs.keep_on_fail` calls `env-down` (E14-T9).
2. `10-preflight.yml`: fails if `registry/<env_id>.json` exists, if month-to-date AWS spend > $22 (Budgets API), if the LLM ledger read from bootstrap `ledger/` (`python -m llm_gateway.ledger_export mtd`, E15-T6) is >= $20, or if the account is within 14 days of its 6-month end (account creation date from an input variable). Creates nothing on failure.
3. `20-build-images.yml` (parallel with 30): arm64 buildx of `fa-api` and `fa-kong`, tag = git sha, skipped if the tag exists in ECR; outputs digests.
4. `30-infra.yml`: `core` stack apply; GitHub environment secrets are written to SSM through `TF_VAR`s (D23).
5. `40-migrate-seed.yml` and `50-ingest-index.yml`: `aws ecs run-task` of the api image (commands owned by E16 and E17: `migrate-seed`, `ingest-index`), wait for exit code 0, upload `seed-report`, `corpus_stats`.
6. `60-backend.yml` (`app` apply with the image digests) then `70-frontend.yml` (`edge` apply, SPA build upload to the SPA bucket, CloudFront invalidation, registry status `up`, TTL armed).
7. Timings of every step are written to `env-report.json`.
`80-smoke` is E14-T11; `eval-run` is E18.

Out of scope: destroy (E14-T9), the smoke content (E14-T11).

## Acceptance criteria
- [ ] Given `actionlint` over `.github/workflows/`, then it exits 0 and every `uses:` is pinned by commit SHA (`tests/infra/test_workflows.py::test_actions_pinned`).
- [ ] Given an existing `registry/<env_id>.json`, when `10-preflight` runs, then it fails and `aws resourcegroupstaggingapi get-resources --tag-filters Key=env,Values=<env_id>` is empty (preflight creates nothing).
- [ ] Given `mtd` exits 3 (ledger >= $20), then `10-preflight` fails with a message naming the ledger (`test_workflows.py::test_preflight_ledger_gate` with a stubbed command).
- [ ] Given a real dispatch with `corpus=skeleton`, then the run ends with registry status `up`, `env-report.json` holds a duration per job, and `/healthz` returns 200 at the public URL (run link in the PR).
- [ ] Given `50-ingest-index` is forced to fail (input `fail_at=50`) and `keep_on_fail=false`, then `env-down` runs automatically; with `keep_on_fail=true` it does not (both run links in the PR).
