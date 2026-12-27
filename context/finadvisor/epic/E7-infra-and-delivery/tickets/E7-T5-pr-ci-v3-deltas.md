---
key: "E7-T5"
title: "PR CI v3 deltas: PG17 service, IaC checks, no Kafka"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T13", "E7-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":363,"id":7043442505,"node_id":"I_kwDOSfd6OM8AAAABo9JnSQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/363"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Move the kept E0 CI and local stack to the v3 shape: PG17 plus pgvector everywhere, no Kafka anywhere, the `iac` job (created in E7-T3 for `bootstrap`) widened to every Terraform stack plus checkov, and actionlint added.

## Description
Why (14.3): "`integration`: pytest with a `pgvector/pgvector` service container on PG17 with pgvector 0.8.1 (same major as RDS, D19); Alembic upgrade; the L0 leak matrix ... the Kafka service container of the v2 plan is gone (ADR-046). `iac`: `terraform fmt -check`, `terraform validate`, tflint, checkov; no AWS credentials needed; `plan` runs only with the plan-ro role on dispatch." PR CI "calls no paid service" (D17).

[16.2](../../../arch/deep-dive/16-everything-as-code.md#162-what-is-code) puts `tests/ci/` and actionlint on the CI/CD workflows. [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract): PR CI produces "SARIF from checkov and trivy".

Starting point (master after E0-T16): `.github/workflows/ci.yml` has `backend-integration` with a `pgvector/pgvector:0.8.5-pg16` service and an `apache/kafka` service; `ci/pg_major` holds `16`; `docker-compose.yml` runs `postgres` (pg16) and `kafka`; Kafka also appears in `Makefile`, `.env.example`, `.env.integration`, `tests/compose/check_compose.sh`, `tests/ci/test_ci_workflow.py`, `docs/ci.md`, `docs/testing.md` and the kept test helpers `backend/tests/helpers/{kafka_control,test_kafka_control,test_compose_only}.py`, `backend/tests/integration/{conftest,test_kafka_reachable,test_kafka_stopped_fixture}.py`, `backend/tests/conftest.py`, `backend/tests/test_service_gate.py`. The `iac` job in `ci.yml` exists after E7-T3 and covers `terraform/bootstrap` only. Edit these; do not rewrite `ci.yml`.

Do:
1. PG17: set `ci/pg_major` to `17`; change the pgvector image in `ci.yml` (service) and `docker-compose.yml` to the same `pgvector/pgvector:0.8.1-pg17` pinned by digest (14.3: PG17 with pgvector 0.8.1, the version of RDS), so `scripts/check_pg_major.sh` still passes.
2. No Kafka: remove the `kafka` service from `ci.yml` and `docker-compose.yml`, the `kafka-stop` / `kafka-start` targets and the `kafka` word in `DEPS_UP` in the `Makefile`, the Kafka keys in `.env.example` and `.env.integration` (including `KAFKA_HOST_PORT`), the Kafka parts of `check_compose.sh`, the Kafka helpers and tests listed above (delete `kafka_control.py`, its tests and the `kafka_stopped` fixture; keep every non-Kafka helper and test), and the Kafka lines in `docs/ci.md` and `docs/testing.md`. Update `tests/ci/test_ci_workflow.py` expectations; do not weaken the checks that still apply.
3. `iac` job: run fmt, validate (with `-backend=false`) and tflint in every directory matching `terraform/*/` except `terraform/spikes` (glob, so E7-T6 to E7-T10 stacks are covered when they land), then `checkov -d terraform --framework terraform --skip-path terraform/spikes`; SARIF uploaded as a workflow artifact. Optional `workflow_dispatch` input `plan` runs `terraform plan` with the `plan-ro` role.
4. actionlint: a step (pinned version and checksum) that checks every file in `.github/workflows/`.
5. trivy: keep the `trivy` job; it scans `fa-api` and, after E2-T2, `fa-kong`. Upload its SARIF as a workflow artifact.
6. The workflow keeps `permissions: contents: read` and has no AWS credentials in PR runs.
7. PR CI gets no `OPENAI_API_KEY` (14.4): no workflow triggered by `pull_request` reads it from GitHub secrets or environment secrets. A job that needs a value to boot uses a fixed dummy string.
The `kong-config` job already exists (E2-T2): keep it. `eval-smoke` is E5.

Out of scope: lockfile installs, pip-audit, gitleaks (E0-T13/E0-T14), the `kind` job (E8-T23), pruning the Kafka Python dependency from `pyproject.toml` (dependencies are pruned in a later ticket).

## Acceptance criteria
- [ ] Given the repo, then `git grep -niE 'kafka|redpanda|zookeeper' -- .github docker-compose.yml docker-compose.override.yml Makefile .env.example .env.integration tests backend/tests scripts docs` prints nothing, and `grep -nE 'pgvector/pgvector:0\.8\.1-pg17@sha256' .github/workflows/ci.yml docker-compose.yml` matches both files (`tests/infra/test_workflows.py::test_ci_no_kafka_pg17`).
- [ ] Given a PR, when CI runs, then `backend-integration` shows a `SELECT version()` log line with PostgreSQL 17, `CREATE EXTENSION vector` succeeds, `scripts/check_pg_major.sh` passes with `ci/pg_major` = `17`, and the `compose` job and `backend-static` (including `tests/ci`) stay green (job log links in the PR).
- [ ] Given a deliberately malformed `.tf` file under `terraform/bootstrap`, then the `iac` job fails at `terraform fmt -check`; given the clean tree it passes, and the job log shows checkov ran (both run links in the PR).
- [ ] Given a workflow file with an unknown key under `jobs.<id>`, then the actionlint step fails; on the clean tree `actionlint` exits 0 (both run links in the PR).
- [ ] Given a CI run, then the artifacts hold one SARIF file from checkov and one from trivy (`tests/infra/test_workflows.py::test_ci_sarif_artifacts`).
- [ ] Given a PR run, then no step references `aws-actions/configure-aws-credentials` unless the dispatch `plan` input is true (`tests/infra/test_workflows.py::test_pr_ci_has_no_aws_creds`).
- [ ] Given every workflow triggered by `pull_request`, and the reusable workflows it calls, then none references `secrets.OPENAI_API_KEY` or uses `secrets: inherit`, and a fixture workflow that does either fails the check (`tests/infra/test_workflows.py::test_pr_ci_has_no_openai_key`).
