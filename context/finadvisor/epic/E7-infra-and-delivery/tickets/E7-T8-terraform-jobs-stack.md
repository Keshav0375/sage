---
key: "E7-T8"
title: "Terraform jobs: task definitions for run-task jobs"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6", "E7-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the small stack `terraform/jobs/`, with job task definitions only.
It holds `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger import and the ops jobs.
Its input is the image digests. It is applied after the images exist and before `migrate`.
Task and execution roles, security groups and log groups stay in `core`.
