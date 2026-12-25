---
key: "E7"
title: "Infrastructure and delivery"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E2"]
arch_refs: ["deep-dive/14-delivery-workflows.md#14-delivery-workflows-v3-aws", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-040-aws-target-platform-on-the-free-plan", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054"]
issue: {"repo":"Keshav0375/FinAdvisor","number":354,"id":7043430229,"node_id":"I_kwDOSfd6OM8AAAABo9I3VQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/354"}
updated: "2026-12-25"
---
## Goal
Lane L-INFRA: everything on AWS is Terraform and every environment is built from nothing by manual-dispatch workflows and destroyed after use. Four stacks (`bootstrap` kept, then per env `core`, `app`, `edge`), the edge routes on the Kong 3.9.5 DB-less container that E2 creates, the ALB/CloudFront/WAF edge, the `env-up`, `env-down` and `sweep` workflows, the TTL reaper, the drills and the release/rollback path. Destroy and proof of destroy belong to the walking skeleton, not a later chore.

## Scope
Tickets (see plan.md section 3):
- E7-T1 spike S-A1 (CloudFront on the free plan, SSE, 30 s read timeout)
- E7-T2 spike S-K1, edge part: SSE no-buffer and the four edge plugins (the model part is E2-T9)
- E7-T3 spike Lambda + EventBridge on the free plan
- E7-T15 edge routes and `X-FA-*` stripping in the existing `kong/` from E2-T10 (depends on E7-T2 and E2-T10)
- E7-T4 Terraform `bootstrap`
- E7-T5 Terraform `core`
- E7-T6 Terraform `app`
- E7-T7 Terraform `edge`
- E7-T8 `env-up` workflows 1a-1g
- E7-T9 `env-down` and `sweep`
- E7-T10 PR CI v3 deltas
- E7-T11 skeleton smoke `80-smoke` (phase 1 gate)
- E7-T12 TTL reaper
- E7-T13 `reindex-drill` and `erasure-drill`
- E7-T14 release and rollback

Out of scope: application code and its tests (other lanes), CloudWatch alarms and dashboards (E8), the eval harness and `eval-run` job (E5), real clients, a second region, any paid plan upgrade.

## ADRs
ADR-040 (AWS target platform), ADR-041 (CloudFront, ALB, Kong at the edge), ADR-054 (model egress through Kong, `/llm/*` not public), ADR-052 (dispatch workflows, TTL, destroy and sweep), ADR-053 (build order, destroy in the skeleton).

## Exit criteria
From 14.10:
- Clean clone: PR CI green on lockfile installs; no long-lived AWS key in GitHub secrets (OIDC only).
- `env-up` from nothing to green `80-smoke` in <= 60 min (bootstrap excluded), timings in `env-report.json`.
- `env-down` + `sweep` in <= 25 min with 0 env-tagged and 0 untagged billable resources.
- A forced failure in `50-ingest-index` triggers auto `env-down`; a forgotten env is reaped after `ttl_hours=1`.
- Spike results S-A1, S-K1 and the Lambda check are ADR addenda with a recorded fallback choice.

## Re-plan 2026-12-20 (pruned master)
- E7-T4: now also recreates `terraform/` from scratch for AWS and adds the `iac` CI job (fmt, validate, tflint on `bootstrap`) plus `tests/infra/`; it must be added to master required checks by the coordinator after merge. Stays M (grew slightly: CI job and test scaffolding). No network-policy guard script returns (arch asks none; the no-NAT check is a plan test in E7-T5).
- E7-T10: grew S to M. Kept master still has Kafka (compose service, CI service, `Makefile`, env files, test helpers) and PG16 (`ci/pg_major`, compose and CI images), so it now removes Kafka everywhere and moves all to PG17 as well as widening `iac` to all stacks with checkov. depends_on adds E7-T4.
- E7-T15: adds the edge routes to the `kong/` that E2-T10 creates (no v2 `kong/` exists); status reset from in_progress to todo and the stale v2 branch cleared.
- E7-T1..T3, T5..T9, T11..T14: unchanged.
