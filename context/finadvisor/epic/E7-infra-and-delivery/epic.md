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
Tickets (see plan.md section 3):
- E7-T1 spike S-A1 (CloudFront on the free plan, SSE, 30 s read timeout)
- E7-T2 spike Lambda + EventBridge on the free plan
- E7-T3 Terraform `bootstrap`
- E7-T4 `terraform/github` and the scheduled drift workflow
- E7-T5 PR CI v3 deltas
- E7-T6 Terraform `core`: network, RDS, buckets, Cognito, SSM, cluster
- E7-T7 all IAM roles, security groups and log groups of `core`
- E7-T8 `fa-kong` service image and DB-less `kong.yml`
- E7-T9 Terraform `jobs`: job task definitions
- E7-T10 both ALBs, listeners and rules in `core`
- E7-T11 Terraform `app`
- E7-T12 Terraform `edge`
- E7-T13 `env-up` workflows 1a-1g
- E7-T14 Cognito demo users and the release manifest
- E7-T15 `jobs schema-check`
- E7-T16 `env-down` and `sweep`
- E7-T17 structured JSON logging with redaction
- E7-T18 skeleton smoke `80-smoke` (phase 1 gate)
- E7-T19 release gate, `eval-run` workflow and the deterministic CI gate (the eval harness itself is E5)
- E7-T20 TTL reaper
- E7-T21 `_deploy` and `deploy-demo` with rollback per object
- E7-T22 the smoke check step and the live rollback drill
- E7-T23 erasure ledger, proof and drill
- E7-T24 `reindex-drill`, `erasure-drill` and the `index-flip` job

Out of scope: application code and its tests (other lanes), CloudWatch alarms and dashboards (E8), the eval harness (E5), the whole prod profile (E8), real clients, a second region, any paid plan upgrade of the demo account.

## ADRs
- ADR-040 (AWS target platform), ADR-041 (CloudFront and ALB; ADR-070 replaces its use of Kong at the edge), ADR-052 (dispatch workflows, TTL, destroy and sweep), ADR-053 (build order, destroy in the skeleton), ADR-054 (model egress through Kong), ADR-058 (Valkey), ADR-059 (demo and prod).
- ADR-068 (ECS Fargate ARM), ADR-070 (the api is the edge, Kong is internal only), ADR-071 (Kong as its own service behind an internal ALB), ADR-073 (images built once, promoted by digest), ADR-074 (rollback per object and deploy order), ADR-075 (demo runs the real Kong path), ADR-077 (everything as code).

## Exit criteria
From [14.10](../../arch/deep-dive/14-delivery-workflows.md#1410-done-checks), demo part:
- Clean clone: PR CI green with lockfile installs only; `eval-smoke` offline, 0 live calls, <= 5 min.
- `env-up` from nothing to green `80-smoke` in <= 60 min (bootstrap excluded), timings in `env-report.json`.
- `env-down` + `sweep` in <= 25 min with 0 env-tagged and 0 untagged billable resources; next-day `cost-check` shows only session-hour items.
- A forced failure in `50-ingest-index` triggers auto `env-down`.
- A forgotten env is removed by the layer-1 reaper after TTL (test with `ttl_hours=1`).
- No long-lived AWS key in GitHub secrets (OIDC only).
- A forced bad image rolls back (tested with `deploy-demo`).
- Spike results S-A1 and the Lambda check are ADR addenda with a recorded fallback choice.
