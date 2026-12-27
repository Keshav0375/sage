# E7 ticket content: who builds what (planner, 2026-12-27)
Binding for the E7 writers and the checker, after ticket-content.md. It settles overlaps between tickets; the facts are in arch/.

| Subject | Ticket | Not in |
|---|---|---|
| Rulesets, environments; `drift` workflow on `bootstrap` and `github` with `plan-ro` | T4 | prod stacks in drift: E8-T9 |
| Bootstrap: state bucket (state, evals, ledger, persist), OIDC + 3 demo roles, 2 budgets, alarm SNS topic, ECR repos `fa-api` and `fa-kong` with retention (keep 30, untagged 14 days, basic scan), Resource Explorer index, cost tag `env`, X-Ray Transaction Search | T3 | prod account, ECR signing: E8-T9 |
| `iac` CI job over all stacks, checkov, tflint, actionlint, trivy | T5 | |
| `core` base: VPC, RDS, S3 (incl. CloudFront log bucket), Cognito pool, SSM, ECS cluster, Glue and Athena, ALL task and execution roles, ALL security groups (also those of the ALBs, port 80 in the demo), ALL log groups | T6 | ALBs |
| `core` ALBs: public and internal ALB, listeners, target groups, rules (path allowlist, secret header and its value, default fixed 404 JSON), written in `terraform/core/` | T9 (arch 16.2 names T9; the sentence in ticket-map.md section 4 does not count) | T6 |
| `app` stack demo: services `api` (task api + worker + valkey) and `kong`, circuit breaker, health checks, drain values, `skip_destroy`, one image variable per service | T9 | alarms, dashboards, ADOT, prod sizes: E8 |
| `fa-kong` as an internal service: `/llm/*` routes only, status 8100, no user route, no `X-FA-*` work | T7 | first `kong/`: E2-T2 |
| `jobs` stack: every job task definition of arch 14.4, sidecars, inputs (two digests and the schema image) | T8 | job commands |
| CloudFront, SPA bucket + OAC, WAF flag with the size rule (413 `INPUT_TOO_LONG`), Cognito app client, CloudFront standard logs, S-A1 fallback | T10 | WAF rate rule and own domain: E8-T19 |
| `env-up` 1a-1f and the umbrella: `jobs` applied in `40-migrate-seed`, preflight stops ($28 AWS, $20 LLM ledger), demo Cognito users seed, first manifest after a green `80-smoke` | T11 | `80-smoke` body: T15 |
| `jobs schema-check` command, committed fingerprint, step after `migrate` in `40-migrate-seed` | T12 | daily prod schedule: E8 |
| Destroy order, deregistration of task definition revisions, `sweep`, prod account refusal, time <= 25 min | T13 | |
| `80-smoke` with every check of arch 14.5 row 1g; answer cache key check is in T18 | T15 | |
| Gate module, `eval-run`; the report holds image digests and git sha | T16 | |
| Reaper layers 1 and 2: all services to 0, all ALBs by tag, RDS; prod account refusal | T17 | |
| `_deploy` (all inputs), `deploy-demo`, deploy order, smoke check with `smoke-ledger-check`, manifest and schema image file, rollback on failure, forced bad image test, `skip_destroy` and provider-state proofs, secret rollback, runbook | T18 | promotion, signing, approval, alarms: E8 |
| Reindex job with `index-flip`, demo drills | T20 | `ops-prod` action: E8-T18 |

Rules for the text
- Demo Valkey is on localhost in the `api` task. `api` and `worker` reach Kong through the internal ALB on HTTP :80. Jobs use the sidecar on localhost:8000.
- User path: CloudFront, public ALB, `api`. No text says that users, CloudFront or the public ALB reach Kong.
- epic.md: delete the "Re-plan 2026-12-20" section, add the v3.3 ADRs (068 to 077 that E7 uses), and make goal, scope and exit criteria match arch 14.10.
- Keep frontmatter `key`, `issue`, `branch`, `pr`, `status` and the file name. Change `title`, `size`, `depends_on` and `arch_refs` only where needed; report each change.
- A dependency must have a lower ticket number (or an earlier epic).
- Every criterion names a test or a command with its expected result. A plan criterion names its test file and test function.
