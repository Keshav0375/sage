---
key: "E7-T12"
title: "Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T1", "E7-T10", "E7-T11"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/04-components-and-responsibilities.md#41-cloudfront-and-waf-d22-adr-041", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only"]
issue: {"repo":"Keshav0375/FinAdvisor","number":369,"id":7043448131,"node_id":"I_kwDOSfd6OM8AAAABo9J9Qw","url":"https://github.com/Keshav0375/FinAdvisor/issues/369"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the per-env `edge` stack: CloudFront with the SPA bucket and the public ALB as origins, WAF with a 16 KB body rule, CloudFront logs and the Cognito app client, with the fallback if S-A1 failed.

## Description
Why (14.4): "`edge` | CloudFront (+ WAF flag, default on; ...), SPA bucket with OAC, Cognito app client (callback URLs need the CloudFront domain). The api reads the client id, so `edge` comes before `app`". The public ALB, its rules and the secret header are in `core` (E7-T10).

Build `terraform/edge/` (state key `envs/<env_id>/edge.tfstate`), variable `edge_mode` from the ADR-041 addendum of E7-T1 (default `cloudfront`).

1. Distribution on `*.cloudfront.net`. Default behaviour: the SPA S3 bucket through OAC (Block Public Access; the bucket policy allows only this distribution). The SPA bucket has `force_destroy = true`, so `env-down` can delete it with the build in it. SPA deep links such as `/callback` are rewritten to `/index.html` by a CloudFront Function on this behaviour only (ASSUMPTION). No distribution-wide `custom_error_response`: it would replace the API error bodies.
2. One more behaviour, `/v1/*`, to the public ALB (demo: HTTP :80) with the header `X-Origin-Verify` from SSM. Caching off, all methods. Forwards `Authorization`, `Idempotency-Key`, `Last-Event-ID` and `CloudFront-Viewer-Address`. Origin read timeout as E7-T1 measured (30 s).
3. WAF web ACL (scope CloudFront), attached when `waf_enabled` is true (default). 3 rules:
   - `AWSManagedRulesCommonRuleSet` with `SizeRestrictions_BODY` in count mode.
   - Size rule: body of a `/v1/*` request over 16,384 bytes, oversize handling `MATCH`, custom response 413 `application/json`: `{"error":{"code":"INPUT_TOO_LONG","message":"Input is too long","retryable":false}}`, no `request_id`.
   - `AWSManagedRulesKnownBadInputsRuleSet`.
4. CloudFront standard logs v2 to the log bucket of `core` (30 days, set on that bucket, ASSUMPTION). Select the fields: no `cs-uri-query`, `cs(Referer)` or `cs(Cookie)`.
5. Cognito app client: authorization code with PKCE, no secret; callback `https://<public domain>/callback` and logout URL. Explicit auth flows include `ALLOW_ADMIN_USER_PASSWORD_AUTH` and `ALLOW_REFRESH_TOKEN_AUTH` (the smoke login of E7-T18). Also `aws_cognito_user_pool_domain` on the `core` pool, prefix `fa-<env_id>` (ASSUMPTION), for the managed login.
6. `edge_mode=alb_https` (only if S-A1 failed): no distribution, WAF or SPA bucket; the app client uses the public ALB DNS name from `core`; and the api serves the built SPA (a static mount in `backend/src/main.py`, built into `fa-api`).
7. Outputs: `public_url`, distribution id, SPA bucket name, app client id (read by `jobs` and `app`), Cognito domain (read by `70-frontend`).

Out of scope: the SPA build and upload (E3, E7-T13), the WAF rate rule and the own domain (E8-T22), the ALB and its listeners (E7-T10).

## Acceptance criteria
- [ ] `terraform validate`, tflint and checkov pass for both `edge_mode` values.
- [ ] Given `waf_enabled=false`, then the plan has no web ACL; with `true`, one ACL with exactly the 3 rules of item 3, both managed groups (`AWSManagedRulesCommonRuleSet` and `AWSManagedRulesKnownBadInputsRuleSet`), `SizeRestrictions_BODY` in count mode, and the size rule with `MATCH`, 16384 and the 413 `INPUT_TOO_LONG` body (`tests/infra/test_edge_plan.py::test_waf_rules`).
- [ ] Given the plan JSON, then the SPA bucket blocks public access and its policy allows only `cloudfront.amazonaws.com` with this distribution ARN, and it has `force_destroy=true` (`test_edge_plan.py::test_spa_oac_only`).
- [ ] Given the plan JSON, then only `/v1/*` has the ALB origin, it forwards the four headers with caching off, and the distribution has no `custom_error_response` (`test_edge_plan.py::test_v1_behaviour`).
- [ ] Given the plan JSON, then the log delivery writes to the `core` log bucket and its record fields hold none of the three fields of item 4 (`test_edge_plan.py::test_log_fields`).
- [ ] Given each mode, then the app client callback URL is `https://<domain of that mode>/callback` and it has no secret; in `alb_https` mode the plan has no distribution (`test_edge_plan.py::test_callback_matches_mode`). If E7-T1 picked `alb_https`: `backend/tests/test_spa_static.py::test_api_serves_spa` gets `index.html` on `/` and `/callback`, and `/v1/me` still answers 401.
- [ ] Given the plan JSON, then the app client has `ALLOW_ADMIN_USER_PASSWORD_AUTH` in `explicit_auth_flows` (`test_edge_plan.py::test_client_auth_flows`).
- [ ] Given a built env in `cloudfront` mode: `GET /v1/me` without a token returns 401; a 17 KB `POST /v1/chat` returns 413 with code `INPUT_TOO_LONG`; a 12 KB body is not blocked by WAF (output in the PR).
- [ ] Given the plan JSON, then there is one `aws_cognito_user_pool_domain` with the prefix of this env and the output `cognito_domain` holds its host (`tests/infra/test_edge_plan.py::test_user_pool_domain`).
