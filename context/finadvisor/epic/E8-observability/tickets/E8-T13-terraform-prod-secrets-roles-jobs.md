---
key: "E8-T13"
title: "Terraform prod core: secrets, roles, jobs and the schema-check schedule"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T7", "E7-T9", "E8-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/07-scaling-failure-modes-and-recovery.md#prod-topology", "deep-dive/07-scaling-failure-modes-and-recovery.md#database-size-and-connections", "deep-dive/07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Part of the split of the ticket E8-T12: secrets, roles, jobs and the `schema-check` schedule.
