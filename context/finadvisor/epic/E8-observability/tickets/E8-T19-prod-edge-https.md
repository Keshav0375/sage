---
key: "E8-T19"
title: "Prod edge: own domain, HTTPS to the origin and a WAF rate rule"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T10", "E8-T13", "E8-T16", "E8-T18"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Prod is served on an own domain, uses HTTPS from browser to ALB and blocks one IP that sends too many requests.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "own domain and ACM certificate, HTTPS only from CloudFront to the ALB (self-signed is not allowed), WAF rate rule". 6.5: "WAF, per IP: 2,000 per 5 min, blocked at the edge".

Needs a domain name from Keshav (open question 3).

Build:
1. `terraform/dns-prod/` (new), applied before `app`: DNS zone records (Route 53, ASSUMPTION) and the ACM certificate with DNS validation for `app.<domain>` and `origin.<domain>` (us-east-1). Output `certificate_arn` for E8-T13.
2. `terraform/edge/` with `profile=prod`: alias `app.<domain>` with the certificate; ALB origin `origin.<domain>`, `https-only`, TLS 1.2 or later; `origin.<domain>` points to the ALB. `edge_mode=alb_https` (self-signed) is refused for prod.
3. WAF web ACL always on: the 2 managed rules of E7-T10 and a rate rule, 2,000 requests per 5 minutes per IP, action block. The limit is variable `waf_rate_limit` (default 2000), so the load test can raise it for its run.
4. Cognito app client callback `https://app.<domain>/callback`.

Failure: an unvalidated certificate fails the apply before the listener changes.

Out of scope: a private ALB with a CloudFront VPC origin (first security review).

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov, then they pass for `dns-prod` and `edge` with `profile=prod`; the demo plan tests of E7-T10 still pass.
- [ ] Given the prod plan JSON, then the ALB origin is `https-only` and the viewer certificate is the ACM one (`tests/infra/test_edge_prod_plan.py::test_https_origin`).
- [ ] Given `profile=prod` with `edge_mode=alb_https` or `waf_enabled=false`, then validation fails (`test_edge_prod_plan.py::test_no_self_signed_no_waf_off`).
- [ ] Given the prod plan JSON, then the ACL has 3 rules and the rate rule blocks at 2000 per IP (`test_edge_prod_plan.py::test_waf_rate_rule`).
- [ ] Given the live stack, then `curl -sI https://app.<domain>/v1/me` returns 401, a plain HTTP request to the ALB gets no answer, and a request to the ALB without `X-Origin-Verify` cannot succeed (outputs in the PR).
