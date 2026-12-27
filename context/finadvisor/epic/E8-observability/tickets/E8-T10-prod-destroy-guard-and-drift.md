---
key: "E8-T10"
title: "Add the prod destroy guard and drift check"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T9", "E7-T4"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/15-images-and-rollback.md#153-promotion-and-signing", "deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-077-everything-as-code", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Part of the split of the ticket E8-T9: destroy guard and drift.
