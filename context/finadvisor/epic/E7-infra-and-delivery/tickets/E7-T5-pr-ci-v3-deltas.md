---
key: "E7-T5"
title: "PR CI v3 deltas: PG17 service, IaC checks, no Kafka"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T13", "E7-T3", "E2-T5"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":363,"id":7043442505,"node_id":"I_kwDOSfd6OM8AAAABo9JnSQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/363"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Move the kept E0 CI and local stack to the v3 shape: PG17 plus pgvector everywhere, no Kafka anywhere, `ci-infra.yml` (created in E7-T3) widened: the `iac` job covers every Terraform stack plus checkov, and a `workflows` job with actionlint is added.

## Description
Why (14.3): "`integration`: pytest with a `pgvector/pgvector` service container on PG17 with pgvector 0.8.1 (same major as RDS, D19); Alembic upgrade; the L0 leak matrix ... the Kafka service container of the v2 plan is gone (ADR-046). `iac`: `terraform fmt -check`, `terraform validate`, tflint, checkov; no AWS credentials needed; `plan` runs only with the plan-ro role on dispatch." PR CI "calls no paid service" (D17).

[16.2](../../../arch/deep-dive/16-everything-as-code.md#162-what-is-code) puts `tests/ci/` and actionlint on the CI/CD workflows. [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract): PR CI produces "SARIF from checkov and trivy".

Starting point (master after E0-T16): `.github/workflows/ci.yml` has `backend-integration` with a `pgvector/pgvector:0.8.5-pg16` service and an `apache/kafka` service; `ci/pg_major` holds `16`; `docker-compose.yml` runs `postgres` (pg16) and `kafka`; Kafka also appears in `Makefile`, `.env.example`, `.env.integration`, `tests/compose/check_compose.sh`, `tests/ci/test_ci_workflow.py`, `docs/ci.md`, `docs/testing.md`, `docs/repo-layout.md`, `backend/tests/test_settings.py` and the kept test helpers `backend/tests/helpers/{kafka_control,test_kafka_control,test_compose_only}.py`, `backend/tests/integration/{conftest,test_kafka_reachable,test_kafka_stopped_fixture}.py`, `backend/tests/conftest.py`, `backend/tests/test_service_gate.py`. The `iac` job is in `ci-infra.yml` (made by E7-T3) and covers `terraform/bootstrap` only. Edit these files.

After E2-T3 there is no `ci.yml`: its jobs are in `ci-backend.yml`, `ci-security.yml` and `ci-compose.yml`, and `kong-config` is in `ci-kong.yml` (E2-T5). E7-T3 made `ci-infra.yml` with the jobs `iac` and `infra-gate`. Widen these files; do not edit or re-create `ci.yml`. Where the starting point above names `ci.yml`, edit the file that now holds that job.

Do:
1. PG17: set `ci/pg_major` to `17`; change the pgvector image in `ci-backend.yml` (service) and `docker-compose.yml` to the same `pgvector/pgvector:0.8.1-pg17` pinned by digest (14.3: PG17 with pgvector 0.8.1, the version of RDS), so `scripts/check_pg_major.sh` still passes.
2. No Kafka: remove the `kafka` service from `ci-backend.yml`, `ci-compose.yml` and `docker-compose.yml`, the `kafka-stop` / `kafka-start` targets and the `kafka` word in `DEPS_UP` in the `Makefile`, the Kafka keys in `.env.example` and `.env.integration` (including `KAFKA_HOST_PORT`), the Kafka parts of `check_compose.sh`, the Kafka helpers and tests listed above (delete `kafka_control.py`, its tests and the `kafka_stopped` fixture; keep every non-Kafka helper and test), and the Kafka lines in `docs/ci.md` and `docs/testing.md`. Update `tests/ci/test_ci_workflow.py` expectations; do not weaken the checks that still apply.
3. `iac` job of `ci-infra.yml` (keep the `pytest tests/infra` and `terraform test` steps of E7-T3): run fmt, validate (with `-backend=false`) and tflint in every directory matching `terraform/*/` except `terraform/spikes` (glob, so E7-T6 to E7-T12 stacks are covered when they land), then `checkov -d terraform --framework terraform --skip-path terraform/spikes`; SARIF uploaded as a workflow artifact. Optional `workflow_dispatch` input `plan` runs `terraform plan` with the `plan-ro` role.
4. New job `workflows` in `ci-infra.yml` (14.3): actionlint (pinned version and checksum) on every file in `.github/workflows/`, the `tests/ci` tests (move that step from `backend-static`), `tests/infra/test_workflows.py` and the header compare test of [17.9](../../../arch/deep-dive/17-frontend.md#179-security-headers-csp-sanitizing) (`tests/infra/test_edge_plan.py`; it comes with E7-T12, which lands after this ticket, and runs as soon as the file exists). The job installs pytest and the same pinned Terraform as `iac`, without AWS credentials. Add the job `changes` (shown name `infra-changes`) with the infra paths of [14.3.1](../../../arch/deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079) point 2 (`terraform/`, `scripts/`, `infra/`, `tests/`, `.github/`, `frontend/deploy/`); extend `ci_gate.py changed` if it cannot take these paths. `infra-gate` needs `changes`, `iac` and `workflows`. The workflow keeps no `paths` filter, least-privilege permissions, a concurrency group and a time limit on each job.
5. trivy: keep the `trivy` job of `ci-security.yml`; it scans `fa-api` and, after E2-T5, `fa-kong`. Upload its SARIF as a workflow artifact.
6. Each PR workflow keeps `permissions: contents: read` and has no AWS credentials in PR runs.
7. PR CI gets no `OPENAI_API_KEY` (14.4): no workflow triggered by `pull_request` reads it from GitHub secrets or environment secrets. A job that needs a value to boot uses a fixed dummy string.
The `kong-config` job already exists in `ci-kong.yml` (E2-T5): keep it. `eval-smoke` is E5.

Out of scope: lockfile installs, pip-audit, gitleaks (E0-T13/E0-T14), the `kind` job (E8-T25), pruning the Kafka Python dependency from `pyproject.toml` (dependencies are pruned in a later ticket).

Live run: none (tests of this ticket).

## Tests
- Unit: none. The ticket has no application code.
- Integration: `tests/compose/check_compose.sh`. No new backend test: the present integration suite runs on PG17.
- Plan / workflow: `tests/infra/test_workflows.py`, `tests/ci/test_workflow_rules.py`, `tests/ci/test_ci_workflow.py`, `tests/ci/test_branch_rules.py`, `tests/ci/test_check_pg_major.py`

## Acceptance criteria
- [ ] Given the repo, then `git grep -niE 'kafka|redpanda|zookeeper' -- .github docker-compose.yml docker-compose.override.yml Makefile .env.example .env.integration tests backend/tests scripts docs ':!tests/infra/test_workflows.py'` prints nothing, and `grep -nE 'pgvector/pgvector:0\.8\.1-pg17@sha256' .github/workflows/ci-backend.yml docker-compose.yml` matches both files (`tests/infra/test_workflows.py::test_ci_no_kafka_pg17`).
- [ ] Given `ci-backend.yml`, then `backend-integration` runs `SELECT version()`, the Alembic upgrade (it creates the `vector` extension) and `scripts/check_pg_major.sh` with no `continue-on-error`, and the `workflows` job runs `tests/ci` (`tests/infra/test_workflows.py::test_backend_integration_checks_pg17`); `ci/pg_major` is `17` (`tests/ci/test_check_pg_major.py::RepoFilesTest::test_expected_major_file_holds_17`), and `ci-compose.yml` runs `tests/compose/check_compose.sh`.
- [ ] Given `ci-infra.yml`, then the `iac` job runs `terraform fmt -check`, validate and tflint over the `terraform/*/` glob and runs checkov, none with `continue-on-error` or `|| true`, and a fixture workflow that hides a failure fails the check (`tests/infra/test_workflows.py::test_iac_job_steps`).
- [ ] Given `ci-infra.yml`, then the `workflows` job runs actionlint at a pinned version with a checksum check, on every file in `.github/workflows/`, with no `continue-on-error` (`tests/infra/test_workflows.py::test_actionlint_step`).
- [ ] Given a CI run, then the artifacts hold one SARIF file from checkov (`ci-infra.yml`) and one from trivy (`ci-security.yml`) (`tests/infra/test_workflows.py::test_ci_sarif_artifacts`).
- [ ] Given a PR run, then no step references `aws-actions/configure-aws-credentials` unless the dispatch `plan` input is true (`tests/infra/test_workflows.py::test_pr_ci_has_no_aws_creds`).
- [ ] Given every workflow triggered by `pull_request`, and the reusable workflows it calls, then none references `secrets.OPENAI_API_KEY` or uses `secrets: inherit`, and a fixture workflow that does either fails the check (`tests/infra/test_workflows.py::test_pr_ci_has_no_openai_key`).
- [ ] Given `ci-infra.yml`, then `infra-gate` needs `changes`, `iac` and `workflows`, and each gate needs all jobs of its file (`tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`; the job list is in `tests/ci/test_ci_workflow.py::WorkflowPolicyTest::test_every_job_is_present`).
- [ ] Given `ci-infra.yml`, then it always starts, with no path filter on the workflow (`tests/ci/test_workflow_rules.py::test_no_workflow_path_filter`), and the gate runs with `if: always()`, passes on success or skipped by path and fails on failure or cancelled (`::test_gate_results`).
- [ ] Given every workflow file, then each has least-privilege permissions, a concurrency group and a time limit on each job (`tests/ci/test_workflow_rules.py::test_workflow_basics`).
- [ ] Given one green run, then `infra-gate` is a required check on `master` and `main`, set by `.github/scripts/branch_rules.py` of E2-T3 (`tests/ci/test_branch_rules.py::test_required_checks_are_job_ids`; command output in the PR; GitHub only, no AWS).
- [ ] Given a changed file under `frontend/deploy/` (or another infra path of item 4), then the infra jobs run; given only a file under `frontend/src/`, they do not (`tests/ci/test_workflow_rules.py::test_infra_paths`).
- [ ] Given `ci-infra.yml`, then the `changes` job has the shown name `infra-changes` (`tests/ci/test_workflow_rules.py::test_infra_changes_name`).
- [ ] Given `ci-infra.yml`, then it runs `python -m pytest tests/infra` (so the header compare test runs once E7-T12, which lands later, adds it) (`tests/infra/test_workflows.py::test_ci_infra_runs_header_test`).
