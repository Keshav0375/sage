---
key: "E7-T1"
title: "Spike S-A1: CloudFront free plan, SSE and 30 s read timeout"
type: "spike"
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
Measure whether CloudFront on the AWS free plan can front an SSE stream with a 30 s origin read timeout and 15 s pings, and record the edge mode E7-T12 must build.

## Description
Why: "CloudFront availability on the free plan is UNCONFIRMED (spike S-A1)" (ADR-041); S-A1 asks "CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings" and names the fallback "ALB HTTPS with an imported self-signed cert, SPA served by api" (10.1).

Do (half a day, throwaway Terraform under `terraform/spikes/s-a1/`, destroyed at the end, tags `stack=spike`):
1. Create a CloudFront distribution (default `*.cloudfront.net` cert, free plan) with an S3 OAC origin and an ALB custom origin carrying a custom origin header; origin read timeout 30 s.
2. Origin is a tiny FastAPI app emitting `event: delta` lines and a `: ping` comment every 15 s for 90 s.
3. Measure from a client: first-byte time of each event, whether events arrive incrementally (not buffered to the end), whether the stream survives 90 s, and whether the free plan allows the distribution at all (and a WAF web ACL with `AWSManagedRulesCommonRuleSet` and one size rule).
4. Record measured numbers, then destroy everything.

The fallback that E7-T12 builds if the spike fails ([14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)): the public ALB gets an HTTPS listener with an imported self-signed certificate, the api serves the SPA, port 443 accepts `demo_allowed_cidrs` (empty by default) and there is no secret-header rule.

Out of scope: the production `edge` stack (E7-T12) and the real api. The model path (Kong) is not part of this spike.

## Tests
- Unit: none. A throwaway spike: `measure.py` is itself the measurement, and its output goes into the note.
- Integration: none. The measure needs the deployed distribution in the sandbox account.

## Acceptance criteria
- [ ] Given the spike run, then `grep -cE '^(plan_allowed|buffering_observed|survived_90s|waf_attached): (yes|no)$' docs/spikes/S-A1.md` prints `4`, and the note lists the arrival time of every event and ping.
- [ ] Given `survived_90s: yes`, then in the recorded timestamps no gap between two received chunks is above 30 s and each `delta` arrives within 2 s of its send time, measured by the command `python terraform/spikes/s-a1/measure.py <url>` (exit 0; output pasted in the note).
- [ ] Given the note, then `grep -cE '^edge_mode = (cloudfront|alb_https)$' docs/spikes/S-A1.md` prints `1`, and ADR-041 has an addendum with the measured numbers and that line (PR link in the ticket PR).
- [ ] Given the spike resources, when the run ends, then `aws resourcegroupstaggingapi get-resources --tag-filters Key=stack,Values=spike` returns an empty list (output pasted in the note).
