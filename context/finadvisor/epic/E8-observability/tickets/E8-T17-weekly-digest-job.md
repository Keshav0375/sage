---
key: "E8-T17"
title: "Add the weekly-digest job: rescan deployed images, check that digests exist"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T16"]
arch_refs: ["deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the `weekly-digest` job.
It scans the deployed images again.
It checks that the deployed digests still exist.
Part (c) of the former deploy-prod ticket.
