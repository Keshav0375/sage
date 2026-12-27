---
key: "E7-T12"
title: "Add jobs schema-check with a committed schema fingerprint"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6", "E7-T8", "E7-T11"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `jobs schema-check` to the `fa-api` image.
It reads columns, indexes, policies, role flags, grants and `alembic_version`.
It compares them with a committed fingerprint.
CI regenerates the fingerprint from the migrations on an empty PG17 and compares.
It runs after migrate, and daily in prod.
