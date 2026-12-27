---
key: "E7-T4"
title: "Add terraform/github and the scheduled drift workflow"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "decision-logs.md#adr-077-everything-as-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Put GitHub rulesets and environments in `terraform/github/`.
Add a scheduled `terraform plan` workflow that finds drift (daily is an ASSUMPTION).
The drift job reads with the role `plan-ro`.
The first apply and each later change run from a laptop, with the plan in the PR.
