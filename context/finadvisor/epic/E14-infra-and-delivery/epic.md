---
key: "E14"
title: "Infrastructure and delivery"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/14-delivery-workflows.md#14-delivery-workflows-v3-aws", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-040", "decision-logs.md#adr-041", "decision-logs.md#adr-052"]
issue: {"repo":"Keshav0375/FinAdvisor","number":354,"id":7043430229,"node_id":"I_kwDOSfd6OM8AAAABo9I3VQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/354"}
updated: "2026-12-15"
---
## Goal
Lane L-INFRA: everything on AWS is Terraform and every environment is built from nothing by manual-dispatch workflows and destroyed after use. Four stacks (`bootstrap` kept, then per env `core`, `app`, `edge`), the Kong 3.9.5 DB-less image, the ALB/CloudFront/WAF edge, the `env-up`, `env-down` and `sweep` workflows, the TTL reaper, the drills and the release/rollback path. Destroy and proof of destroy belong to the walking skeleton, not a later chore.

## Scope
Tickets (see plan.md section 3):
- E14-T1 spike S-A1 (CloudFront on the free plan, SSE, 30 s read timeout)
- E14-T2 spike S-K1 (Kong 3.9.5 SSE no-buffer, unlicensed OSS plugins)
- E14-T3 spike Lambda + EventBridge on the free plan
- E2-T5 Kong 3.9.5 image and DB-less `kong.yml` (kept key, retargeted)
- E14-T4 Terraform `bootstrap`
- E14-T5 Terraform `core`
- E14-T6 Terraform `app`
- E14-T7 Terraform `edge`
- E14-T8 `env-up` workflows 1a-1g
- E14-T9 `env-down` and `sweep`
- E14-T10 PR CI v3 deltas
- E14-T11 skeleton smoke `80-smoke` (phase 1 gate)
- E14-T12 TTL reaper
- E14-T13 `reindex-drill` and `erasure-drill`
- E14-T14 release and rollback

Out of scope: application code and its tests (other lanes), CloudWatch alarms and dashboards (E20), the eval harness and `eval-run` job (E18), real clients, a second region, any paid plan upgrade.

## ADRs
ADR-040 (AWS target platform), ADR-041 (CloudFront, ALB, Kong at the edge), ADR-052 (dispatch workflows, TTL, destroy and sweep), ADR-053 (build order, destroy in the skeleton).

## Exit criteria
From 14.10:
- Clean clone: PR CI green on lockfile installs; no long-lived AWS key in GitHub secrets (OIDC only).
- `env-up` from nothing to green `80-smoke` in <= 60 min (bootstrap excluded), timings in `env-report.json`.
- `env-down` + `sweep` in <= 25 min with 0 env-tagged and 0 untagged billable resources.
- A forced failure in `50-ingest-index` triggers auto `env-down`; a forgotten env is reaped after `ttl_hours=1`.
- Spike results S-A1, S-K1 and the Lambda check are ADR addenda with a recorded fallback choice.
