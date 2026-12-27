---
key: "E8-T22"
title: "Prod cutover: app domain and Cognito callback, test the edge"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T12", "E8-T11", "E8-T14", "E8-T15", "E8-T18", "E8-T21"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":507,"id":7315818976,"node_id":"I_kwDOSfd6OM8AAAABtA6J4A","url":"https://github.com/Keshav0375/FinAdvisor/issues/507"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Prod is served on `app.<domain>`, and tests show that the origin takes HTTPS only and the WAF blocks an IP that sends too many requests.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "Cutover (E8-T22): CloudFront alias, `app.` record, Cognito callback. The WAF rate rule is not part of it. ASSUMPTION: a second `infra-prod` run with the input `cutover`."

The zone and certificates come from `terraform/dns-prod/` (E8-T11). The `origin.` record and HTTPS on the ALBs are in `core` (E8-T14). The WAF rate rule (08 8.3: 2,000 requests per 5 minutes per IP) is on from the first `edge` apply, so it is not switched by the cutover.

Build:
1. `.github/workflows/infra-prod.yml`: input `cutover` (boolean, default false). The workflow passes `cutover=true` to `terraform/edge/` only when the input is true; else the committed value applies.
2. `terraform/edge/`, prod, with `cutover=true`: CloudFront alias `app.<domain>` with the `app.` certificate of `dns-prod`, the `app.` record, and the Cognito app client callback and logout URLs on `https://app.<domain>`. The `edge` output `public_url` is `https://app.<domain>`.
3. A later `infra-prod` run must keep the cutover, also when the operator does not set the input. The drift plan (`drift`, role `plan-ro`) must then show no change. So after the first cutover run, commit `cutover = true` in the prod variables of `terraform/edge/`; the input only forces it for that first run.
4. After the cutover the smoke check of `_deploy` uses `app.<domain>` (15.6). Change its host setting (E8-T18).
5. Add the cutover step to `docs/runbooks/deploy-prod.md`. Run it only after the baseline deploy of E8-T21 passed.
6. After the `infra-prod` cutover run, run `deploy-prod` with `manifest=current` and `scope=spa`. It rebuilds the SPA from the sha of the manifest with the present `edge` outputs, so with `https://app.<domain>` (the SPA step of E8-T18), and replaces the zip of that sha.

Failure: a certificate that is not validated fails the apply before the alias exists; the CloudFront default domain keeps working.

Out of scope: certificates and zone (E8-T11), ALB listeners (E8-T14), a private ALB with a CloudFront VPC origin (first security review).

## Acceptance criteria
- [ ] Given the prod `edge` plan with `cutover=false`, then there is no alias, no `app.` record and the callback is the CloudFront domain; with `true`, all three use `app.<domain>` (`tests/infra/test_edge_prod_plan.py::test_cutover`).
- [ ] Given either value of `cutover`, then the plan has the rate rule (limit 2000 per IP, action block) and the ALB origin is `origin.<domain>` with `https-only` (`test_edge_prod_plan.py::test_rate_rule_and_https_origin`).
- [ ] Given the repo after the cutover, then the committed prod value is `cutover = true` and the workflow passes no `cutover` value when the input is false (`tests/infra/test_edge_prod_plan.py::test_cutover_persisted`).
- [ ] Given the cutover is done, when `infra-prod` runs again without the input and `drift` runs, then both show 0 changes (run links in the PR).
- [ ] Given the live stack, then `curl -si https://app.<domain>/v1/me` returns 401, `curl http://origin.<domain>` and `curl https://origin.<domain>` from a laptop get no answer, and the smoke user can log in and ask on `app.<domain>` (outputs in the PR).
- [ ] Given more than 2,000 requests from one IP to `app.<domain>` within 5 minutes, then WAF blocks that IP (command and WAF metric in the PR).
- [ ] Given stubbed `edge` outputs with `app.<domain>`, then the built bundle holds `https://app.<domain>/callback` and not the CloudFront domain (`test_deploy_prod.py::test_spa_redirect_uri`).
