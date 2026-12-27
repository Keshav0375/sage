# E8 tickets against the final v3.3 arch (2026-12-27)
Details: tickets-e8-a.md (T1 to T12), tickets-e8-b.md (T13 to T23, epic.md), tickets-e8-check.md (first check, before the fix round).
STATUS: fix round and re-check not finished yet.

| Ticket | What changed |
|---|---|
| E8-T1 | arch quote; the sidecar goes in the `api` and `worker` task definitions; the addendum check can fail |
| E8-T2 | worker traces, no inbound `traceparent`, ADOT sidecar in `terraform/app/` with a test |
| E8-T3 | 15 metric names (5 prod only), `open_streams`, dashboard widgets |
| E8-T4 | demo alarms as arch 9.4, 14 in prod named, thresholds tested |
| E8-T5 | binds `trace_sample`; all sampling steps tested |
| E8-T6 | preflight limit $28; extends the `10-preflight` checks; open-reservation rule on import |
| E8-T7 | arch quote (public ALB); `roles` failure case |
| E8-T8 | supplies `replay_running()` for `/readyz`; roles come from E8-T11 |
| E8-T9 | ECR retention, signing, account setup, role grants, demo repo policy, prod part of drift |
| E8-T10 | written in full |
| E8-T11 | prod `core`: 3 subnet types, NAT per zone, write-only secrets, roles; `erase` and `erasure-replay` job definitions |
| E8-T12 | written in full; HTTPS on both ALBs, alias records, WAF rate rule, real apply checks |
| E8-T13 | three services, autoscaling on `open_streams`, digest ownership, Kong host = internal Kong name |
| E8-T14 | 14 alarms, 15 metric names, daily `schema-check` schedule with SNS alert |
| E8-T15 | written in full: copy, compare, tag, sign, verify |
| E8-T16 | rewritten around `_deploy`: approval, gate and expand-only checks, alarm rollback, smoke check, prod SPA build and zip, runbook |
| E8-T17 | written in full |
| E8-T18 | written in full: `ops-prod`, first prod deploy steps 2 to 4, real-environment checks |
| E8-T19 | cutover only, with an SPA rebuild for the `app.` address; edge tests |
| E8-T20 | `ops-prod` `restore`, grants, switch as code, data check command, drill |
| E8-T21 | written in full |
| E8-T22 | load test by committed variables, fuse and keep-alive checks, rollback drill with a minimum object list |
| E8-T23 | written in full |
| epic.md | goal, scope, exit criteria, depends_on |

## Frontmatter changes
| Ticket | Change |
|---|---|
| E8-T3 | title "EMF metrics (15 names, 10 in demo) and one dashboard" |
| E8-T6 | depends_on adds E8-T5 |
| E8-T8 | depends_on adds E8-T7 |
| E8-T11 | title "Terraform prod core: network, RDS Multi-AZ, Valkey, secrets and roles"; depends_on adds E7-T8, E7-T9 |
| E8-T12 | depends_on adds E7-T10 |
| E8-T13 | title "Terraform prod app: three services in 2 zones with autoscaling"; depends_on E7-T7, E7-T9, E8-T3, E8-T11, E8-T12 (E8-T10 removed) |
| E8-T14 | depends_on adds E8-T3, E8-T11, E7-T12 |
| E8-T15 | depends_on adds E7-T18 |
| E8-T16 | title "Add deploy-prod: approval, gate check, alarm rollback, smoke"; depends_on E7-T8, E7-T16, E7-T18, E8-T12, E8-T13, E8-T14, E8-T15 |
| E8-T17 | title "Add the weekly-digest job: rescan images, check that digests exist"; depends_on adds E8-T9 |
| E8-T18 | depends_on adds E7-T20, E4-T10 |
| E8-T19 | title "Prod cutover: app domain and Cognito callback, test the edge"; depends_on adds E8-T10, E8-T12 |
| E8-T20 | title "Add the prod restore action and drill: restore, replay, switch" |
| E8-T22 | title "Load test prod and run the rollback drill (launch gate)"; depends_on adds E2-T14 |
| E8-T23 | depends_on adds E2-T14 |
| E8 epic.md | depends_on adds E3, E5, E6 |

No size changed.

## Open
- Arch gaps (tickets carry an ASSUMPTION): 08:93 lacks `AdminGetUser` and `ListUsers`; no arch text names an owner for the `erase` and `erasure-replay` definitions; 16.2 puts `cognito_user.py` outside the image build folder (tickets use `backend/scripts/ops/`).
- Proposed splits, if the boss counts them as L: E8-T9 (account and roles / guard and drift), E8-T11 (network and data / secrets, roles, jobs), E8-T12 (workflow / HTTPS and edge values), E8-T18 (ops jobs and workflow / first deploy), E8-T22 (load test / rollback drill).
- For the E7 planner to confirm: the Cognito user pool domain (E7-T6 or E7-T10); the daily `schema-check` schedule that E7-T8 and E7-T12 hand to E8 is in E8-T14.
