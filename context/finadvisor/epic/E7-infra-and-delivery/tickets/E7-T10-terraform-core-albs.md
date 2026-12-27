---
key: "E7-T10"
title: "Terraform core: both ALBs, listeners and rules"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#42-alb-d22", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Part of the split of the ticket E7-T11: both ALBs, listeners and rules in `core`.
