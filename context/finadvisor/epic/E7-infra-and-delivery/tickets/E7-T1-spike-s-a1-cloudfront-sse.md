---
key: "E7-T1"
title: "Spike S-A1: CloudFront free plan, SSE and 30 s read timeout"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/10-open-questions.md#101-phase-0-spikes", "deep-dive/04-components-and-responsibilities.md#41-cloudfront-and-waf-d22-adr-041", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge"]
issue: {"repo":"Keshav0375/FinAdvisor","number":362,"id":7043441606,"node_id":"I_kwDOSfd6OM8AAAABo9Jjxg","url":"https://github.com/Keshav0375/FinAdvisor/issues/362"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Measure whether CloudFront on the AWS free plan can front an SSE stream with a 30 s origin read timeout and 15 s pings, and record the edge mode E7-T10 must build.

## Description
Why: "CloudFront availability on the free plan is UNCONFIRMED (spike S-A1)" (ADR-041); S-A1 asks "CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings" and names the fallback "ALB HTTPS with an imported self-signed cert, SPA served by api" (10.1).

Do (half a day, throwaway Terraform under `terraform/spikes/s-a1/`, destroyed at the end, tags `stack=spike`):
1. Create a CloudFront distribution (default `*.cloudfront.net` cert, free plan) with an S3 OAC origin and an ALB custom origin carrying a custom origin header; origin read timeout 30 s.
2. Origin is a tiny FastAPI app emitting `event: delta` lines and a `: ping` comment every 15 s for 90 s.
3. Measure from a client: first-byte time of each event, whether events arrive incrementally (not buffered to the end), whether the stream survives 90 s, and whether the free plan allows the distribution at all (and a WAF web ACL with 2 managed rules).
4. Record measured numbers, then destroy everything.

Out of scope: the production `edge` stack (E7-T10), Kong in the path.

## Acceptance criteria
- [ ] Given the spike run, then `docs/spikes/S-A1.md` is committed with: plan-allowed yes/no, per-event arrival timestamps, observed buffering yes/no, stream survival at 90 s, WAF attach yes/no.
- [ ] Given the note, then ADR-041 has an addendum with the measured numbers and one explicit decision line: `edge_mode = cloudfront` or `edge_mode = alb_https` (the self-signed fallback of 14.4).
- [ ] Given the spike resources, when the run ends, then `aws resourcegroupstaggingapi get-resources --tag-filters Key=stack,Values=spike` returns an empty list (output pasted in the note).
