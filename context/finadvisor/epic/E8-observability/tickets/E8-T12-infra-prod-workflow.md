---
key: "E8-T12"
title: "Add the infra-prod workflow with approval"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T11", "E8-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `.github/workflows/infra-prod.yml`: plan, `prod` environment approval, apply.
It applies `dns-prod`, `core` and `edge` with the role `prod-deploy`.
It takes no image digest.
