---
key: "E8-T14"
title: "Add the infra-prod workflow with approval"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T12", "E8-T10", "E8-T11", "E8-T13"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/07-scaling-failure-modes-and-recovery.md#prod-topology", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "decision-logs.md#adr-077-everything-as-code", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: {"repo":"Keshav0375/FinAdvisor","number":499,"id":7315813192,"node_id":"I_kwDOSfd6OM8AAAABtA5zSA","url":"https://github.com/Keshav0375/FinAdvisor/issues/499"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
An approved `infra-prod` run applies `dns-prod`, `core` and `edge` to the prod account, with HTTPS to both load balancers and the WAF on.

## Description
For: prod profile. The demo works without this ticket. Why (14.5 row 8a): "`infra-prod` (approval, role `prod-deploy`) | `cutover` | applies `dns-prod`, `core`, `edge`; no digest". It is step 1 of the first prod deploy. 14.4: "the prod WAF rate rule is on from the first apply". 8.3: the public ALB is "HTTPS only, ACM certificate" in prod; the internal ALB is HTTPS with a certificate for our domain.

Build:
1. `.github/workflows/infra-prod.yml` (`workflow_dispatch` only, actions pinned by SHA, no image digest input). Job `plan` uses `plan-ro` and shows the plan of each stack whose inputs exist. Job `apply` has `environment: prod` (required reviewer) and the role `prod-deploy`, then plans and applies `dns-prod`, `core`, `edge`, in that order (the split is an ASSUMPTION). Both stop unless the account id equals `prod_account_id` of `infra/accounts.json`. Only `apply` gets the `prod` environment secrets (write-only, E8-T13).
2. `terraform/core/`, `profile=prod`: HTTPS 443 listeners on the public and the internal ALB with the E8-T11 certificates, no port 80; the path rules, secret header rule and default fixed 404 of E7-T10 unchanged; alias records for `origin.<domain>` (public ALB) and the internal Kong name (internal ALB). The public ALB has no Kong target.
3. `terraform/edge/`, `profile=prod`: ALB origin `origin.<domain>`, `https-only`, TLS 1.2 or later; WAF always on with the managed rules of E7-T12 and a rate rule, 2,000 requests per 5 minutes per IP, action block (variable `waf_rate_limit`, default 2000). `edge_mode=alb_https` and `waf_enabled=false` fail validation for prod. The CloudFront default domain stays until the cutover.
4. `docs/runbooks/infra-prod.md`: first run (delegate the name servers while the certificate validation waits, 16.4), and the key rotation run: `infra-prod` adds the new parameter (a commit adds the version to `secret_versions`, a later one moves `secret_current`), then `_deploy` with `current` (8.4).

Failure: a failed stack makes the job red and later stacks do not run. Fix and run again.

Out of scope: the `cutover` input, the `app.<domain>` alias and record and the Cognito callback (E8-T21), `jobs` and `app` (E8-T18), the zone and certificates (E8-T11).

## Acceptance criteria
- [ ] Given `actionlint`, then it passes; the only trigger is `workflow_dispatch`, there is no digest input, `apply` has `environment: prod` and `prod-deploy`, `plan` uses `plan-ro` without secrets, and the stack order is `dns-prod`, `core`, `edge` (`tests/infra/test_infra_prod.py::test_workflow_shape`).
- [ ] Given another account id, then both jobs stop before Terraform runs (`test_infra_prod.py::test_prod_account_only`).
- [ ] Given the prod `core` plan JSON, then both ALBs have only HTTPS 443 listeners with the right certificate, both alias records exist, and no public ALB target is Kong (`tests/infra/test_core_prod_plan.py::test_https_and_aliases`).
- [ ] Given the prod `edge` plan JSON, then the ALB origin is `origin.<domain>` and `https-only` (`tests/infra/test_edge_prod_plan.py::test_https_origin`).
- [ ] Given the prod `edge` plan JSON, then the ACL has 3 rules and the rate rule blocks at 2000 per IP; with `edge_mode=alb_https` or `waf_enabled=false` validation fails (`test_edge_prod_plan.py::test_waf_rate_rule`, `::test_no_self_signed_no_waf_off`).
- [ ] Given the demo profile, then the plan tests of E7-T10 and E7-T12 still pass.
- [ ] Given the first real run, then it pauses for approval and ends green (run link in the PR), and `aws acm describe-certificate` shows `ISSUED` for the three certificates (output in the PR).
- [ ] Given a second run with no change, then every stack shows 0 changes (run link in the PR).
- [ ] Given the applied stack, then `terraform show -json` of the state holds no secret value except the header, and `terraform plan` with `plan-ro` and no secret variables shows 0 changes (both checks in the PR).
- [ ] Given the real apply, then `aws rds describe-db-instances` shows `MultiAZ: true` and `aws elasticache describe-replication-groups` shows automatic failover `enabled` (outputs in the PR).
