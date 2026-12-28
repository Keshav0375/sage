---
key: "E9-T8"
title: "Production, paid: domain cutover and edge tests"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E9-T7", "E8-T21"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits"]
issue: {"repo":"Keshav0375/FinAdvisor","number":531,"id":7324021593,"node_id":"I_kwDOSfd6OM8AAAABtIuzWQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/531"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Production, paid: prod is served on `app.<domain>`, the origin takes HTTPS only and the WAF blocks an IP that sends too many requests.
Keshav starts each step and approves the spend. The demo (E9-T1 to T6) does not wait for this ticket.

## Description
For: prod profile. Why ([14.4.1](../../../arch/deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059), step 5): "Cutover (E8-T21): CloudFront alias, `app.` record, Cognito callback. The WAF rate rule is not part of it." Run it only after the baseline deploy of E9-T7 passed. The WAF rate rule (2,000 requests per 5 minutes per IP) is on from the first `edge` apply.

**Cost (paid).** No new resource of its own: prod runs at about $0.50 an hour (ESTIMATE, [02 2.5](../../../arch/deep-dive/02-quality-attributes.md#25-cost-monthly-us-east-1): AWS $363.03 a month at L1). The `--waf` check sends over 2,000 requests; WAF costs $0.60 per million requests (02 2.5), so the requests are under $0.01 (ESTIMATE). The smoke question costs about $0.0094 in OpenAI tokens (ESTIMATE, 02 2.5).

**Steps** (Keshav starts and approves):
1. `gh workflow run infra-prod.yml -f cutover=true`. Approve.
2. `gh workflow run deploy-prod.yml -f manifest=current -f scope=spa` (writes `config.json` again with `https://app.<domain>`, ADR-078; no rebuild).
3. PR: commit `cutover = true` in the prod variables of `terraform/edge/`. Merge.
4. `gh workflow run infra-prod.yml` (no input), then `gh workflow run drift.yml`.
5. `python scripts/infra/edge_test.py <domain>`, then the same with `--waf` (argument form as E8-T21 built it). Run from a laptop. After the `--waf` run your IP stays blocked until the 5 minute window passes.

**When a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. After the merge, run the step again. A certificate that is not validated fails the apply before the alias exists; the CloudFront default domain keeps working.

Out of scope: certificates and zone (E8-T11), ALB listeners (E8-T14), a private ALB with a CloudFront VPC origin (first security review).

## Tests
No new script. Used:
- `.github/workflows/infra-prod.yml` input `cutover` (E8-T21), `deploy-prod.yml` (E8-T18), `drift.yml` (E8-T10).
- `scripts/infra/edge_test.py` (E8-T21). Cutover section of `docs/runbooks/deploy-prod.md` (E8-T21 adds it).

## Acceptance criteria
- [ ] AC1: `aws acm describe-certificate` shows `ISSUED` for the `app.` and `origin.` certificates and the registrar points at the zone name servers (`aws route53 get-hosted-zone`) before the cutover (output in the PR).
- [ ] AC2: The `infra-prod` run with `cutover=true` is green; CloudFront has the alias `app.<domain>` with the `app.` certificate, the `app.` record exists, and the Cognito app client callback and logout URLs are on `https://app.<domain>` (run link and `aws cognito-idp describe-user-pool-client` output in the PR).
- [ ] AC3: `deploy-prod` with `manifest=current`, `scope=spa` is green, and `curl -s https://app.<domain>/config.json` holds no CloudFront domain (run link and output in the PR).
- [ ] AC4: The prod variables of `terraform/edge/` hold `cutover = true` in a merged commit (PR link).
- [ ] AC5: `infra-prod` without the input and then `drift` both show 0 changes (run links in the PR).
- [ ] AC6: `curl -si https://app.<domain>/v1/me` returns 401; `curl http://origin.<domain>` and `curl https://origin.<domain>` from a laptop get no answer (outputs in the PR).
- [ ] AC7: The smoke user logs in and asks on `app.<domain>` and gets `citation` and `done`; `edge_test.py <domain>` exits 0 (output in the PR).
- [ ] AC8: Given more than 2,000 requests from one IP to `app.<domain>` within 5 minutes (`edge_test.py <domain> --waf`), then WAF blocks that IP (command output and WAF blocked-request metric in the PR).
