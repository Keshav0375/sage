---
key: "E8-T18"
title: "Add ops-prod: first prod tenants, users and corpus"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T8", "E8-T16", "E4-T2"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `.github/workflows/ops-prod.yml`, with approval and the role `prod-deploy`.
Actions: `tenant-create`, `user-create` (Cognito user and `users` row together) and `ingest`.
Create the first tenants and users, the smoke tenant and its user, and the first public corpus.
Add the `index-flip` action for the job that E7-T20 builds.
The smoke tenant exists before the first `deploy-prod` with scope `all`.
