---
key: "E8-T23"
title: "Add the kustomize base and the kind CI job"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T2", "E2-T8", "E4-T7", "E7-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-069-kubernetes-manifests-outside-the-release-path"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the kustomize base `deploy/k8s/` and a `kind` CI job.
The manifests are outside the release path and are not deployed.
Last ticket of E8. Nothing depends on it.
If the job is red for 30 days, fix it or delete it.
