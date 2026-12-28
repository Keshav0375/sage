---
key: "E8-T21"
title: "Prod cutover code: app domain, Cognito callback and edge test script"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T12", "E8-T11", "E8-T14", "E8-T15", "E8-T18", "E8-T20"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":507,"id":7315818976,"node_id":"I_kwDOSfd6OM8AAAABtA6J4A","url":"https://github.com/Keshav0375/FinAdvisor/issues/507"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The code can serve prod on `app.<domain>`, and a script can test that the origin takes HTTPS only and the WAF blocks an IP that sends too many requests.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "Cutover (E8-T21): CloudFront alias, `app.` record, Cognito callback. The WAF rate rule is not part of it. ASSUMPTION: a second `infra-prod` run with the input `cutover`."

The zone and certificates come from `terraform/dns-prod/` (E8-T11). The `origin.` record and HTTPS on the ALBs are in `core` (E8-T14). The WAF rate rule (08 8.3: 2,000 requests per 5 minutes per IP) is on from the first `edge` apply, so it is not switched by the cutover.

Build:
1. `.github/workflows/infra-prod.yml`: input `cutover` (boolean, default false). The workflow passes `cutover=true` to `terraform/edge/` only when the input is true; else the committed value applies.
2. `terraform/edge/`, prod, with `cutover=true`: CloudFront alias `app.<domain>` with the `app.` certificate of `dns-prod`, the `app.` record, and the Cognito app client callback and logout URLs on `https://app.<domain>`. The `edge` output `public_url` is `https://app.<domain>`.
3. A later `infra-prod` run must keep the cutover, also when the operator does not set the input. The drift plan (`drift`, role `plan-ro`) must then show no change. The prod variables of `terraform/edge/` hold `cutover`, committed as `false` here; the live cutover commits `true` after its first run (runbook step). The input only forces it for that first run.
4. The smoke check host of `_deploy` comes from the `edge` output `public_url`, so it uses `app.<domain>` after the cutover (15.6, E8-T18).
5. Add the cutover step to `docs/runbooks/deploy-prod.md` (E8-T20): run `infra-prod` with `cutover`, only after the baseline deploy passed; then `deploy-prod` with `manifest=current`, `scope=spa`, which writes `config.json` again with the present `edge` outputs (E8-T18, ADR-078); commit `cutover = true`; run `infra-prod` and `drift` and expect 0 changes; run the edge test script.
6. `scripts/infra/edge_test.py` (new, name ASSUMPTION), input: the domain. Checks: `GET https://app.<domain>/v1/me` returns 401; `http://origin.<domain>` and `https://origin.<domain>` give no answer; the smoke user logs in (as E8-T18 item 5: admin-initiated auth with operator credentials, password from SSM; ASSUMPTION) and asks on `app.<domain>`; with `--waf`, more than 2,000 requests from one IP within 5 minutes get blocked. It prints one line per check and exits 1 on a fail.

Failure: a certificate that is not validated fails the apply before the alias exists; the CloudFront default domain keeps working.

Out of scope: certificates and zone (E8-T11), ALB listeners (E8-T14), a private ALB with a CloudFront VPC origin (first security review). Live run: E9-T8. This ticket does not wait for the first prod deploy.

## Tests
- Unit: `tests/infra/test_edge_test.py` (`test_me_and_origin`, `test_smoke_question`, `test_waf`), `tests/infra/test_deploy_prod.py` (`test_spa_redirect_uri`).
- Integration: none. The change is Terraform, a workflow input and a script that sends HTTPS requests; recorded responses cover it.
- Plan / workflow: `tests/infra/test_edge_prod_plan.py` (`test_cutover`, `test_rate_rule_and_https_origin`, `test_cutover_persisted`).

## Acceptance criteria
- [ ] Given the prod `edge` plan with `cutover=false`, then there is no alias, no `app.` record and the callback is the CloudFront domain; with `true`, all three use `app.<domain>` (`tests/infra/test_edge_prod_plan.py::test_cutover`).
- [ ] Given either value of `cutover`, then the plan has the rate rule (limit 2000 per IP, action block) and the ALB origin is `origin.<domain>` with `https-only` (`test_edge_prod_plan.py::test_rate_rule_and_https_origin`).
- [ ] Given the committed prod variables, then `cutover` is set there (`false` in this ticket), the workflow passes no `cutover` value when the input is false, and with a committed `true` and no input the plan keeps the alias, the `app.` record and the callback (`tests/infra/test_edge_prod_plan.py::test_cutover_persisted`).
- [ ] Given recorded responses (401; refused or timed-out origin; a login and an answer with `citation` and `done`), then the script exits 0; given an origin that answers or a status other than 401, it exits 1 and names the check (`tests/infra/test_edge_test.py::test_me_and_origin`, `::test_smoke_question`).
- [ ] Given recorded responses where requests are blocked after the limit, then the `--waf` check passes; where 2,500 requests are all served, it fails (`tests/infra/test_edge_test.py::test_waf`).
- [ ] Given stubbed `edge` outputs with `app.<domain>`, then the written `config.json` holds no CloudFront domain, any redirect URI in it is `https://app.<domain>/callback`, and the smoke check host is `app.<domain>` (`tests/infra/test_deploy_prod.py::test_spa_redirect_uri`).
