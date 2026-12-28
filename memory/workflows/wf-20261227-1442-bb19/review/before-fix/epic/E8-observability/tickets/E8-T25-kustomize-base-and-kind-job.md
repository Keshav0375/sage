---
key: "E8-T25"
title: "Add the kustomize base and the kind CI job"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T4", "E2-T10", "E2-T16", "E4-T7", "E7-T5", "E7-T8"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-069-kubernetes-manifests-outside-the-release-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":512,"id":7315822686,"node_id":"I_kwDOSfd6OM8AAAABtA6YXg","url":"https://github.com/Keshav0375/FinAdvisor/issues/512"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`deploy/k8s/` runs `api`, `worker`, `kong`, `postgres` and `valkey` on a local `kind` cluster in CI, outside the release path.

## Description
Why (ADR-069): "`deploy/k8s/` holds one kustomize base: `api`, `worker`, `kong`, `postgres`, `valkey`. CI runs it on a local `kind` cluster. It is not in the release path and gates no merge of product code." No Helm, no operator, no GitOps. Effort about 3 days, upkeep about 0.5 day a month (ESTIMATE). It is the last ticket of E8 and nothing depends on it.

Build:
1. `deploy/k8s/kustomization.yaml` and one manifest set for each of the five: Deployments and Services (`postgres` and `valkey` with the same images as compose, no persistent volume), probes, resource requests, and a migration Job (`jobs migrate`). `worker` uses the `fa-api` image with its worker command. Config in ConfigMaps; secret values are made by the CI job and are never in git.
2. A `kind` job in `.github/workflows/ci-infra.yml` (E7-T5): build `fa-api` and `fa-kong`, load them into `kind`, `kubectl apply -k deploy/k8s`, wait for the rollouts and the migration Job, run `tests/k8s/smoke.sh` (name ASSUMPTION). Kong's upstream is a stub (`OPENAI_UPSTREAM_URL`, E2-T4) with fake keys, so no call leaves the runner. No AWS role. Actions pinned by SHA. The `infra-gate` job needs `kind`.
3. The job is not itself a required check. So that it gates no merge of product code (ADR-069), in a PR it runs only when `deploy/k8s/**`, `tests/k8s/**` or `ci-infra.yml` changes, and it runs on every push to `master` and `main`; a skipped job passes the gate (ASSUMPTION). No path filter on the workflow itself.
4. `deploy/k8s/README.md`: how to run it locally, and the rule: "if the job is red for 30 days, fix it or delete it".

Failure: a red job blocks no merge of product code and no deploy.

Out of scope: EKS, any deploy of these manifests, Ingress, autoscaling, TLS.

## Tests
- Unit: `tests/ci/test_k8s.py` (`test_base_shape`, `test_outside_release_path`).
- Integration: `tests/k8s/smoke.sh` (steps `rollouts`, `healthz`, `unknown-path`, `llm-with-key`, `llm-without-key`) in the `kind` job, with Postgres, Valkey and Kong.
- Plan / workflow: `tests/ci/test_workflow_rules.py` (`test_gate_needs_all_jobs`, `test_gate_results`).

## Acceptance criteria
- [ ] Given `kubectl kustomize deploy/k8s`, then it builds and has Deployments for exactly `api`, `worker`, `kong`, `postgres` and `valkey` and one migration Job (`tests/ci/test_k8s.py::test_base_shape`).
- [ ] Given the `kind` job, then all rollouts and the migration Job complete, `GET /healthz` on `api` is 200 and an unknown path is 404 (`tests/k8s/smoke.sh`, steps `rollouts`, `healthz`, `unknown-path`).
- [ ] Given the cluster, when the smoke script calls `/llm/embeddings` from the `api` pod with the fake key, then the stub answers 200; without a key Kong answers 401 (`tests/k8s/smoke.sh`, steps `llm-with-key`, `llm-without-key`).
- [ ] Given the repository rulesets (`terraform/github/`) and `ci-infra.yml`, then `kind` is not a required check, the job has no AWS credentials, and its path condition is as in item 3 (`tests/ci/test_k8s.py::test_outside_release_path`).
- [ ] Given `ci-infra.yml`, then `infra-gate` needs the `kind` job, passes when it is skipped by path and fails when it fails or is cancelled (`tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`, `::test_gate_results`).
- [ ] Given `gitleaks` on `deploy/k8s/`, then it finds no secret, and the README states the 30-day rule.
