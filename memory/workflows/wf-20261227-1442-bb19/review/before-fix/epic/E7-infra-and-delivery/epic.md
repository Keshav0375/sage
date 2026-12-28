---
key: "E7"
title: "Infrastructure and delivery"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1", "E2", "E3", "E4", "E5", "E6"]
arch_refs: ["deep-dive/14-delivery-workflows.md#14-delivery-workflows-v3-aws", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-040-aws-target-platform-on-the-free-plan", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-068-platform-is-ecs-fargate-arm-not-eks", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":354,"id":7043430229,"node_id":"I_kwDOSfd6OM8AAAABo9I3VQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/354"}
updated: "2026-12-27"
---
## Goal
Lane L-INFRA: everything is code, and everything on AWS is Terraform (ADR-077). This epic builds the demo profile (ADR-059): environments are built from nothing by manual-dispatch workflows and destroyed after use. Stacks: `bootstrap` (from a laptop, kept), then per env `core`, `edge`, `jobs` and `app`. The demo runs two ECS services: one task with `api`, `worker` and Valkey behind the public ALB, and `kong` behind an internal ALB. The user path is CloudFront, public ALB, `api`; only `api`, `worker` and jobs call Kong. It also turns the Kong of E2 into the internal `fa-kong` service and builds the `env-up`, `env-down` and `sweep` workflows, the TTL reaper, the drift workflow, the drills and the release and rollback path (images built once, rollback by release manifest). Destroy and proof of destroy belong to the walking skeleton, not a later chore. The prod profile is in E8.

## Scope
25 tickets (see plan.md section 3):
- E7-T1 spike S-A1 (CloudFront on the free plan, SSE, 30 s read timeout)
- E7-T2 spike Lambda + EventBridge on the free plan
- E7-T3 Terraform `bootstrap`
- E7-T4 `terraform/github` (branch rules, merge settings, environments) and the scheduled drift workflow
- E7-T5 PR CI v3 deltas: widens `ci-infra.yml`
- E7-T6 Terraform `core`: network, RDS, buckets, Cognito, SSM, cluster
- E7-T7 all IAM roles, security groups and log groups of `core`
- E7-T8 `fa-kong` service image and DB-less `kong.yml`
- E7-T9 Terraform `jobs`: job task definitions
- E7-T10 both ALBs, listeners and rules in `core`
- E7-T11 Terraform `app`
- E7-T12 Terraform `edge`
- E7-T13 the build, migration and indexing workflows
- E7-T14 `env-up` and the first deploy workflows
- E7-T15 Cognito demo users and the release manifest
- E7-T16 `jobs schema-check`
- E7-T17 `env-down` and `sweep`
- E7-T18 structured JSON logging with redaction
- E7-T19 release gate, `eval-run` workflow and the deterministic CI gate (the eval harness itself is E5)
- E7-T20 TTL reaper
- E7-T21 `_deploy` and `deploy-demo`: backend deploy with rollback
- E7-T22 frontend deploy with rollback, and the contract check before a deploy
- E7-T23 the smoke code and the smoke check step of `_deploy` (the live rollback drill is E9-T5)
- E7-T24 erasure ledger, proof and drill
- E7-T25 `reindex-drill`, `erasure-drill` and the `index-flip` job

Out of scope: application code and its tests (other lanes), CloudWatch alarms and dashboards (E8), the eval harness (E5), the whole prod profile (E8), real clients, a second region, any paid plan upgrade of the demo account.

## Workflows
| Workflow file | What starts it | What it does | Ticket |
|---|---|---|---|
| `ci-infra.yml` | PR, push | Terraform checks and plan tests, actionlint, `tests/ci`, script tests, header compare test; gate `infra-gate` | E7-T3 (E7-T5 widens it) |
| `bootstrap.yml` | by hand | `plan` of `bootstrap` only, never apply | E7-T3 |
| `drift.yml` | schedule, by hand | reports a difference between git and `bootstrap`, `github` | E7-T4 |
| `env-up.yml` | by hand | calls the others in order; no work of its own beyond the env registry; no gate report needed | E7-T14 |
| `_preflight.yml` | called | spend and env checks before anything is made | E7-T13 |
| `_build.yml` | called | images and the frontend zip, one time per git sha | E7-T13 |
| `infra.yml` | called; by hand | applies `core` and `edge` | E7-T13 |
| `_migrate-seed.yml` | called | applies `jobs`, runs migrate, seed and ledger import | E7-T13 |
| `index.yml` | called; by hand | indexing; action `index-flip` (E7-T25); no deploy, no evaluation | E7-T13 |
| `deploy-backend.yml` | called; by hand | deploys the backend only; green gate report in prod only | E7-T14 (E7-T21 moves it onto `_deploy`) |
| `deploy-frontend.yml` | called; by hand | deploys the frontend only; gets the zip from `_build.yml` if missing; green gate report in prod only | E7-T14 (E7-T22 moves it onto `_deploy`) |
| `_smoke.yml` | called | smoke check | E7-T14 (first version), E7-T23 (smoke code and body) |
| `_deploy.yml` | called only | deploy and rollback per object; gate report checked in prod only | E7-T21, E7-T22 |
| `deploy-demo.yml` | by hand | demo caller of `_deploy` for the rollback test and launch drill; no gate | E7-T21, E7-T22 |
| `eval-run.yml` | called; by hand | evaluation and the gate report (required for prod only); no deploy | E7-T19 |
| `report.yml` | called; by hand | env and eval report | E7-T19 |
| `env-down.yml` | by hand; called on a failed `env-up` | destroy in order | E7-T17 |
| `sweep.yml` | see E7-T17 | proves zero leftovers | E7-T17 |
| `cost-check.yml` | schedule (next day) | informational cost check | E7-T17 |
| `ttl-reaper.yml` | schedule, by hand | starts `env-down` for an env past its TTL | E7-T20 |
| `reindex-drill.yml` | by hand | owner steps, then the reindex drill; no deploy, no evaluation | E7-T25 |
| `erasure-drill.yml` | by hand | erasure drill and proof | E7-T25 |

## ADRs
- ADR-040 (AWS target platform), ADR-041 (CloudFront and ALB; ADR-070 replaces its use of Kong at the edge), ADR-052 (dispatch workflows, TTL, destroy and sweep), ADR-053 (build order, destroy in the skeleton), ADR-054 (model egress through Kong), ADR-058 (Valkey), ADR-059 (demo and prod).
- ADR-068 (ECS Fargate ARM), ADR-070 (the api is the edge, Kong is internal only), ADR-071 (Kong as its own service behind an internal ALB), ADR-073 (images built once, promoted by digest), ADR-074 (rollback per object and deploy order), ADR-075 (demo runs the real Kong path), ADR-077 (everything as code).
- ADR-079 (one workflow for one job, and merge rules).

## Exit criteria
From [14.10](../../arch/deep-dive/14-delivery-workflows.md#1410-done-checks), demo part. No criterion needs a built AWS environment; the live checks are in E9.
- Clean clone: PR CI green with lockfile installs only (all gates); `eval-smoke` offline, 0 live calls, <= 5 min.
- `env-up` order and the `env-report.json` timings fields pass as workflow tests (E7-T14; the <= 60 min run is E9-T2).
- `env-down` order and the sweep checks pass on stubs and recorded responses (E7-T17; the <= 25 min run with 0 leftovers and `cost-check` is E9-T2).
- A failed `env-up` calls `env-down` in the workflow test (E7-T17; the forced failure is E9-T5).
- The reaper dispatches `env-down` for an entry with `ttl_hours=1` on moto and a stubbed `gh` (E7-T20; the live run is E9-T5).
- No long-lived AWS key in GitHub secrets (OIDC only).
- A failed deploy rolls back in the stubbed deploy test (E7-T21, E7-T22; the forced bad image with `deploy-demo` is E9-T5).
- Spike results S-A1 and the Lambda check are ADR addenda with a recorded fallback choice (E7-T1, E7-T2; these spikes are the only work here that uses a real AWS account).
