# E8-T1 to E8-T12 against final v3.3 arch

| key | what changed |
|---|---|
| E8-T1 | 9.1 quote fixed; sidecar goes in `api` and `worker` task definitions; `rg` check now searches "S-O1 addendum" so it can fail |
| E8-T2 | inbound `traceparent` dropped; bound in log context; worker traces; ADOT sidecar in `terraform/app/` in scope, with test; 16.2 ref |
| E8-T3 | 15 metric names (5 prod only); `open_streams` with test; Kong and prod widgets; 7.0 and 16.2 refs; M12: check is one dashboard and no alarm in `dashboard.tf` |
| E8-T4 | 14 prod alarms (was 12); `terraform test` criterion; m2: `fa-outbox-lag` and `fa-api-5xx` criterion |
| E8-T5 | binds `trace_sample`, E2-T13 makes the header; m10: 0.91 and 0.96 steps tested |
| E8-T6 | preflight limit 28; open-reservation rule on import; new dependency; m8: extends `10-preflight` of E7-T11 (no second script), `ledger-import` from E7-T8 |
| E8-T7 | 9.6 quote fixed (public ALB); history note removed; BYPASSRLS case |
| E8-T8 | supplies `replay_running()` for E8-T7; roles marked E8-T11; S3 read error criterion |
| E8-T9 | ECR retention, immutable tags, signing, account setup, `prod-deploy` grants, demo repo policy, prod drift; `plan-ro` trusts default branch; test asserts one budget and one SNS topic |
| E8-T10 | stub written in full (real apply and `ISSUED` check are in E8-T12) |
| E8-T11 | 3 subnet types, NAT per zone, write-only secrets, roles, schedule run role (schedule itself: E8-T14); M4: no `random_password` in prod except the CloudFront header; M5: `AdminGetUser`, `ListUsers`; M6: real apply criteria moved to E8-T12; `erase` and `erasure-replay` in `terraform/jobs/` |
| E8-T12 | stub written in full: workflow, HTTPS on both ALBs, alias records, prod `edge` values, account guard, runbook; holds the two real apply criteria of E8-T11 |

## frontmatter changes
- E8-T3 title: "EMF metrics (max 10 names) and one dashboard" -> "EMF metrics (15 names, 10 in demo) and one dashboard"
- E8-T6 depends_on: E2-T11, E7-T13 -> E2-T11, E7-T13, E8-T5
- E8-T8 depends_on: E7-T19 -> E7-T19, E8-T7
- E8-T11 title: "Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey" -> "Terraform prod core: network, RDS Multi-AZ, Valkey, secrets and roles"
- E8-T11 depends_on: E7-T6, E8-T9 -> E7-T6, E7-T8, E7-T9, E8-T9
- E8-T12 depends_on: E8-T11, E8-T10 -> E7-T10, E8-T10, E8-T11
- Sizes: unchanged

## gaps
Arch conflicts and open points:
1. No arch stack list or ticket in the who-builds-what table owns the `erase` and `erasure-replay` task definitions. E8-T11 keeps them in `terraform/jobs/`, marked ASSUMPTION.
2. Prod `edge` values (HTTPS origin, WAF rate rule) are built in E8-T12. E8-T19 must only do the cutover and tests, and must not build them or `dns-prod` again.
3. Solved: E8-T13 is rewritten.
4. Arch is silent: an older `langfuse-units` object imported after an eval run could lower the month counter. Should E8-T6 keep the larger value?
5. Marked ASSUMPTION because the arch gives no value: internal Kong host label `kong`, `dns-prod` state key, `plan-ro` trust branch, drift skipping never-applied stacks, `infra-prod` plan/apply split.
6. Arch 8.3 (line 93) names only two Cognito actions for `user-create`; `AdminGetUser` and `ListUsers` are marked ASSUMPTION. The E8-T18 half of M5 is outside this file's tickets.

E7 drift (not edited by us; E7 is in edit elsewhere, re-check):
7. E7-T11 preflight refused above $22, arch 9.5 says $28.
8. E7-T9 had the old shape (public ALB to Kong, Kong on localhost) and the ALB in `app`.
9. E7-T3 kept 5 ECR images (arch: 30) and lacked signing, Resource Explorer, cost tag and Transaction Search for the demo.
10. E7-T6 and E7-T20 put task definitions in `core`.

Split proposals (size M but heavy; only if counted L):
11. E8-T9: account stack and roles / guard, demo repo policy and drift.
12. E8-T11: network and data / secrets, roles and job definitions.
13. E8-T12: workflow / HTTPS, aliases and prod `edge`.
