---
key: "E7-T10"
title: "Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T1"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/04-components-and-responsibilities.md#41-cloudfront-and-waf-d22-adr-041", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge"]
issue: {"repo":"Keshav0375/FinAdvisor","number":369,"id":7043448131,"node_id":"I_kwDOSfd6OM8AAAABo9J9Qw","url":"https://github.com/Keshav0375/FinAdvisor/issues/369"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the per-env `edge` stack: CloudFront with an OAC SPA bucket and the ALB origin, the `waf_enabled` flag and the Cognito app client, with the ALB-HTTPS fallback if S-A1 failed.

## Description
Why (14.4): "`edge`: CloudFront (+ WAF flag, default on), SPA bucket with OAC, Cognito app client created or updated here (callback URLs need the CloudFront domain), ALB listener rule locked by CloudFront prefix list + secret header." Fallback (D22): "if CloudFront is blocked on the free plan (spike S-A1), `edge` uses ALB HTTPS with an imported self-signed certificate and the api serves the SPA, and the Cognito app client callback URL uses the ALB DNS name."

Build `terraform/edge/` (state `envs/<env_id>/edge.tfstate`), variable `edge_mode` set from the E7-T1 ADR-041 addendum (`cloudfront` default):
1. `cloudfront` mode: distribution on `*.cloudfront.net`; default behaviour to the SPA S3 bucket via OAC (bucket policy allows only that distribution, Block Public Access); one behaviour, `/v1/*`, to the ALB origin (no `/healthz` or `/readyz` behaviour) with the custom header `X-Origin-Verify` (value from SSM), caching disabled, all headers and methods forwarded, origin read timeout as measured by S-A1, `Idempotency-Key` and `Authorization` forwarded. WAF web ACL (1 ACL, 2 managed rules) attached when `waf_enabled=true` (default).
2. `alb_https` mode: imported self-signed cert on an ALB 443 listener, no CloudFront, no SPA bucket; the api serves the SPA. The ALB is public in this mode and may need a catch-all forward for the SPA, so the listener has an explicit `/llm/*` fixed-403 rule with a higher priority than every forward rule. `ip-restriction` and `key-auth` on Kong stay as the second layer.
3. Cognito app client (Authorization-code + PKCE, no secret) with callback and logout URLs set to the public domain of the chosen mode.
4. Outputs: `public_url`, distribution id, SPA bucket name (consumed by `70-frontend`).

Out of scope: the SPA build (E3), uploading the SPA (E7-T11 `70-frontend`).

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov, then they pass in both `edge_mode` values.
- [ ] Given a plan with `edge_mode=cloudfront` and `waf_enabled=false`, then no `aws_wafv2_web_acl` exists; with `true`, exactly one ACL with 2 rules (`tests/infra/test_edge_plan.py::test_waf_flag`).
- [ ] Given the SPA bucket plan, then Block Public Access is on and the policy principal is `cloudfront.amazonaws.com` conditioned on the distribution ARN (`test_edge_plan.py::test_spa_oac_only`).
- [ ] Given a plan with `edge_mode=cloudfront`, then the only behaviour with the ALB origin is `/v1/*` (`test_edge_plan.py::test_only_v1_to_alb`).
- [ ] Given a plan with `edge_mode=alb_https`, then a `/llm/*` rule with a fixed 403 has a higher priority (lower number) than every forward rule on the listener (`test_edge_plan.py::test_llm_denied_in_alb_mode`).
- [ ] Given a built env in `cloudfront` mode, when `curl https://<public_domain>/v1/me` is sent without a token, then it returns 401 (output in the PR).
- [ ] Given a built env, then the Cognito app client callback URL equals `https://<public_domain>/callback` for the active mode (`test_edge_plan.py::test_callback_matches_mode`).
