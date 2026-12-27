---
key: "E8-T21"
title: "Sync Langfuse datasets, score configs and model prices from git"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T13", "E8-T11", "E8-T12"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-077-everything-as-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Keep Langfuse datasets, score configs and model prices in git.
`scripts/ops/langfuse_sync.py` sends them to Langfuse and has a `--check` mode.
Confirm each Langfuse endpoint in this ticket.
