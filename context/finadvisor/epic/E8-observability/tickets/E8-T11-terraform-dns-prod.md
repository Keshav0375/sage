---
key: "E8-T11"
title: "Terraform dns-prod: zone and certificates"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T9"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-077-everything-as-code", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":496,"id":7315811020,"node_id":"I_kwDOSfd6OM8AAAABtA5qzA","url":"https://github.com/Keshav0375/FinAdvisor/issues/496"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The stack `terraform/dns-prod/` holds the prod domain zone and the three ACM certificates, validated by DNS.

## Description
For: prod profile. The demo has no domain and works without this ticket. Why (14.4.1): "`dns-prod` (`terraform/dns-prod/`; E8-T11): zone and ACM certificates for `origin.`, `app.` and the internal Kong name. `core`: alias records for `origin.` and the internal Kong name. `edge` holds the `app.` record". CloudFront reaches the public ALB only over HTTPS, and a self-signed certificate is not allowed (8.3). The api reaches Kong over HTTPS on the internal ALB.

The live run needs a domain name from Keshav; buying it is a manual step (16.4 step 9). The code and the tests need only the variable and use an example domain.

Build `terraform/dns-prod/` (prod account only; state key `envs/prod/dns-prod.tfstate` in the prod bootstrap bucket, ASSUMPTION; tags as the other stacks):
1. Variables: `domain_name` (required, no default) and `kong_host_label` (default `kong`, ASSUMPTION: the arch gives no internal name).
2. One public Route 53 hosted zone for `domain_name` (Route 53 is an ASSUMPTION).
3. Three ACM certificates in us-east-1 with DNS validation: `origin.<domain>`, `app.<domain>` and `<kong_host_label>.<domain>`. The validation records are in the zone. Add `aws_acm_certificate_validation` for each, so a later stack gets an issued certificate or the apply fails.
4. Outputs: `zone_id`, `name_servers`, `origin_certificate_arn`, `app_certificate_arn`, `kong_certificate_arn`, `origin_name`, `app_name`, `kong_internal_name`.
5. `terraform/README.md`: the delegation step. Point the registrar at the zone's name servers "after the zone exists, before validation ends" (16.4). Show the command that reads them (`aws route53 get-hosted-zone`), because Terraform outputs appear only after the apply ends.

The first apply waits for validation. It fails on timeout when delegation is missing. Run it again after delegation; it creates nothing twice.

Failure: a certificate that is not issued stops the apply before `core` changes.

Out of scope: every alias record (`origin.` and the internal Kong name: E8-T14, in `core`; `app.`: E8-T21, in `edge`), the workflow that applies the stack (E8-T14), buying the domain. Live run: E9-T7.

## Tests
- Unit: none. The change is Terraform and a README.
- Integration: none. No code touches Postgres, Valkey, Kong or S3.
- Plan / workflow: `tests/infra/test_dns_prod_plan.py`

## Acceptance criteria
- [ ] Given `terraform fmt -check`, `validate`, tflint and checkov in `terraform/dns-prod/`, then they pass (commands in the PR).
- [ ] Given the plan JSON, then there is exactly one hosted zone and three certificates for the three names, all in us-east-1 with `validation_method=DNS` (`tests/infra/test_dns_prod_plan.py::test_zone_and_certificates`).
- [ ] Given the plan JSON, then each certificate has a validation record in the zone and a validation resource, and there is no alias record (`test_dns_prod_plan.py::test_validation_no_alias`).
- [ ] Given a plan without `domain_name`, then it fails (`test_dns_prod_plan.py::test_domain_required`).
- [ ] Given the outputs file of the stack, then the eight outputs of item 4 are declared (`test_dns_prod_plan.py::test_outputs`).
