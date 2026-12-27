# E8-T1 to E8-T12 against final v3.3 arch

| key | what changed |
|---|---|
| E8-T1 | 9.1 quote fixed; sidecar goes in `api` and `worker` task definitions; `rg` check now searches "S-O1 addendum" so it can fail |
| E8-T2 | inbound `traceparent` dropped; bound in log context; worker traces; ADOT sidecar in `terraform/app/` in scope, with test; 16.2 ref |
| E8-T3 | 15 metric names (5 prod only); `open_streams` with test; Kong and prod widgets; 7.0 and 16.2 refs |
| E8-T4 | 14 prod alarms (was 12); `terraform test` criterion |
| E8-T5 | one sentence: it binds `trace_sample`, E2-T13 makes the header |
| E8-T6 | preflight limit 28 (was 22); open-reservation rule on import; new dependency |
| E8-T7 | 9.6 quote fixed (public ALB); history note removed |
| E8-T8 | supplies `replay_running()` for E8-T7; roles marked E8-T11; S3 read error criterion |
| E8-T9 | ECR retention, immutable tags, signing, account setup, `prod-deploy` grants, demo repo policy, prod drift; `plan-ro` trusts default branch |
| E8-T10 | stub written in full (real apply and `ISSUED` check are in E8-T12) |
| E8-T11 | 3 subnet types, NAT per zone, write-only secrets (incl. smoke user password), roles (worker grants spelled out, X-Ray), schedule role; `erase` and `erasure-replay` in `terraform/jobs/` |
| E8-T12 | stub written in full: workflow, HTTPS on both ALBs, alias records, prod `edge` values, account guard, runbook |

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
3. E8-T13 (as read by W2) puts the ALB, certificate and `replay-done` grant in `app`; arch puts ALBs and roles in `core`, with three services. It does not mention `open_streams` autoscaling.
4. Arch is silent: an older `langfuse-units` object imported after an eval run could lower the month counter. Should E8-T6 keep the larger value?
5. Marked ASSUMPTION because the arch gives no value: internal Kong host label `kong`, `dns-prod` state key, `plan-ro` trust branch, drift skipping never-applied stacks, `infra-prod` plan/apply split.

E7 drift (not edited):
6. E7-T11 preflight refuses above $22, arch 9.5 says $28; its `10-preflight` repeats E8-T6's three checks and should call `scripts/preflight.sh`.
7. E7-T9 has the old shape (public ALB to Kong, Kong on localhost) and puts the ALB in `app`.
8. E7-T3 keeps 5 ECR images (arch: 30) and lacks signing, Resource Explorer, cost tag and Transaction Search for the demo.
9. E7-T6 and E7-T20 put task definitions in `core`.

Split proposals (size M but heavy; only if counted L):
10. E8-T9: account stack and roles / guard, demo repo policy and drift.
11. E8-T11: network and data / secrets, roles and job definitions.
12. E8-T12: workflow / HTTPS, aliases and prod `edge`.
