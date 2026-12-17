---
key: "E14-T10"
title: "PR CI v3 deltas: PG17 service, IaC checks, no Kafka"
epic: "E14"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E0-T13"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/14-delivery-workflows.md#1410-done-checks", "decision-logs.md#adr-052"]
issue: {"repo":"Keshav0375/FinAdvisor","number":363,"id":7043442505,"node_id":"I_kwDOSfd6OM8AAAABo9JnSQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/363"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Change the finished E0-T13 CI to the v3 shape: a PG17 plus pgvector service container, no Kafka container, and a Terraform `iac` job.

## Description
Why (14.3): "`integration`: pytest with a `pgvector/pgvector` service container on PG17 with pgvector 0.8.1 (same major as RDS, D19); Alembic upgrade; the L0 leak matrix ... the Kafka service container of the v2 plan is gone (ADR-046). `iac`: `terraform fmt -check`, `terraform validate`, tflint, checkov; no AWS credentials needed; `plan` runs only with the plan-ro role on dispatch." PR CI "calls no paid service" (D17).

Edit `.github/workflows/ci.yml` (E0-T13 owns the rest; do not rewrite it):
1. `integration` job: service image `pgvector/pgvector:0.8.1-pg17` (pin a digest), health check, `DATABASE_URL` env; remove any Kafka or Redpanda service container and its env.
2. New `iac` job: setup Terraform 1.17.x, tflint, checkov; runs fmt, validate (with `-backend=false`) and tflint in `terraform/bootstrap`, `core`, `app`, `edge`, then `checkov -d terraform --framework terraform`; SARIF uploaded. Optional `workflow_dispatch` input `plan` runs `terraform plan` with the `plan-ro` role.
3. The workflow sets `permissions: contents: read` and has no AWS credentials in PR runs.
`kong-config` is E2-T5; `eval-smoke` is E18.

Out of scope: lockfile installs, trivy, pip-audit, gitleaks (E0-T13/E0-T14).

## Acceptance criteria
- [ ] Given `ci.yml`, then it contains no `kafka`, `redpanda` or `zookeeper` string and the integration service image is a pinned `pgvector/pgvector` PG17 tag (`tests/infra/test_workflows.py::test_ci_no_kafka_pg17`).
- [ ] Given a PR, when CI runs, then the `integration` job's `SELECT version()` log line shows PostgreSQL 17 and `CREATE EXTENSION vector` succeeds (job log link in the PR).
- [ ] Given a deliberately malformed `.tf` file, then the `iac` job fails at `terraform fmt -check`; given the clean tree it passes (both run links in the PR).
- [ ] Given a PR run, then no step references `aws-actions/configure-aws-credentials` unless the dispatch `plan` input is true (`test_workflows.py::test_pr_ci_has_no_aws_creds`).
