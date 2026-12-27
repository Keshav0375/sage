---
key: "E8-T15"
title: "Promote images to prod: copy by digest, compare, sign, verify"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T16", "E8-T9"]
arch_refs: ["deep-dive/15-images-and-rollback.md#153-promotion-and-signing", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Promote images from the demo account to prod.
Copy by digest, compare the digests, sign and verify.
Part (a) of the former deploy-prod ticket.
