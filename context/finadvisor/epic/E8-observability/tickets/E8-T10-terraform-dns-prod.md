---
key: "E8-T10"
title: "Terraform dns-prod: zone and certificates"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T9"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-077-everything-as-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `terraform/dns-prod/`: the zone and the ACM certificates, with DNS validation.
The certificates are for `origin.`, `app.` and the internal Kong name.
The stack outputs the certificate ARNs.
The alias records for `origin.` and the internal Kong name are in `core`, not here.
