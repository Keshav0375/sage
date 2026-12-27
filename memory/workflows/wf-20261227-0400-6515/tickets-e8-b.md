# E8 tickets, part b (T13 to T23, epic.md)

| key | what changed |
|---|---|
| E8-T13 | Three services (`api`, `kong`, `worker`) in private subnets, autoscaling on `open_streams`, CPU and a floor, digest ownership; certificate, ALB and role text removed; Kong URL host = `kong_internal_name`; apply keeps task counts; real checks moved to T18 |
| E8-T14 | 14 alarms (new `fa-kong-healthy`, `fa-llm-errors`), 15 metric names, outbox missing data breaching, SNS topic from prod `bootstrap`; daily prod `schema-check` schedule; `APP_PROFILE` and unit cap tested; real check moved to T18 |
| E8-T15 | Written in full: promotion step in `_deploy` (copy, compare, tag, sign, verify); unsigned test uses `fa-unsigned-test`; rerun is safe; real-account check moved to T16 |
| E8-T16 | Rewritten around `_deploy`: approval, gate check, expand-only check, rollback alarm names, smoke check, prod SPA step and zip, runbook; full first-deploy check left to T18 |
| E8-T17 | Written in full |
| E8-T18 | Written in full: `ops-prod`, first-deploy steps 2 to 4, `public` tenant row, smoke tenant and user, four Cognito actions, `index-flip` rollback, real checks from T13/T14 |
| E8-T19 | Cutover only (`cutover` input, `app.` alias and record, callback), SPA rebuild after cutover, tests of the rate rule and HTTPS origin |
| E8-T20 | `ops-prod` action `restore`, IAM grants, switch by `removed`/`import`, `erasure check` command, drill erases its synthetic user, runbook |
| E8-T21 | Written in full |
| E8-T22 | Fuse, 502/keep-alive, task size and `open_streams` checks, test user passwords, committed `load_test` values, rollback drill with fixed objects and pass rule (launch gate) |
| E8-T23 | Written in full |
| epic.md | New goal, scope, exit criteria (15 metrics, 14 alarms); "Re-plan 2026-12-20" deleted; 4 more arch_refs; depends_on E0 to E7 |

## Frontmatter changes (no size changed; T18 to T23 also have new arch_refs)
- epic.md depends_on: E0, E1, E2, E3, E4, E5, E6, E7
- T13 title: "Terraform prod app: three services in 2 zones with autoscaling"; depends_on E7-T7, E7-T9, E8-T3, E8-T11, E8-T12 (E8-T10 dropped)
- T14 depends_on adds E7-T12, E8-T3, E8-T11; arch_refs add 14.8.2 and 16.2
- T15 depends_on adds E7-T18
- T16 title: "Add deploy-prod: approval, gate check, alarm rollback, smoke"; depends_on E7-T8, E7-T16, E7-T18, E8-T12, E8-T13, E8-T14, E8-T15
- T17 title: "Add the weekly-digest job: rescan images, check that digests exist"; depends_on E8-T9, E8-T16
- T18 depends_on adds E7-T20, E4-T10
- T19 title: "Prod cutover: app domain and Cognito callback, test the edge"; depends_on adds E8-T10, E8-T12
- T20 title: "Add the prod restore action and drill: restore, replay, switch"
- T22 title: "Load test prod and run the rollback drill (launch gate)"; depends_on adds E2-T14
- T23 depends_on adds E2-T14

## Gaps
For the owner of E8-T1 to T12 (check findings and writer notes, not verified here):
- E8-T11: grant the `api` task role read on `erasure/replay-done/*`.
- E8-T11: check findings M4 (secret values, including `SMOKE_USER_PASSWORD`), M5 (four Cognito actions) and M6 (move real checks to T12).
- E8-T14 schema-check alert: the `bootstrap` SNS topic policy (E8-T9) must let EventBridge publish.
- E8-T9: `plan-ro` trusts only the GitHub environment `prod`; with a required reviewer the scheduled `drift` and `weekly-digest` jobs wait for approval.
- E8-T3: W3 read 14 prod metric names and no `open_streams` (arch: 15) while another planner was editing; check again.

Arch conflicts and holes:
- 08 8.3 names two Cognito actions; T18 has four (two ASSUMPTION, needed by 16.2).
- No prod workflow action runs `erase`; the drill in T20 does it by command override.
- Arch is silent on: whether a `spa`-only run before the first prod manifest writes a partial one (it must not break the first-deploy path, E7-T18); how a later `infra-prod` run without `cutover` keeps the alias; `desired_count` under autoscaling; which dataset items Langfuse syncs; removal of the old instance after a restore switch.
- `_deploy` has no `load_step` input; T13 and T14 use a committed Terraform variable that must match E8-T11.
- E2-T2 says `OPENAI_UPSTREAM_URL` is never set in AWS; the T22 stub run needs it.

ASSUMPTIONs added by the writers, to confirm: `kong` stays at 2 tasks at L1 and L2; smoke login by admin-initiated auth (needs that flow on the `edge` app client); last migrated sha from the schema image's `prod-<sha>` tag; `fa-llm-errors` threshold more than 5 in 5 minutes; `weekly-digest` on prod only; a real restore is named `fa-restore-*`; the schema-check failure rule; operator credentials set the load test passwords.

Splits: none made. E8-T22 is large for M; possible split: load test / rollback drill.

## Last fixes
- N1: T20:22,25,30,32,41,42; T18:25,41
- N2: T9:25,39; T18:53
- N3: T22:22,39
- N4: T16:27,41
- N5: T19:25,41
- N6: T18:50
- N7: T22:24,42
- T16-spa: T16:27,42; T18:49
