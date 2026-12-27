# Arch fix, group a (deep-dive 14, 15, 16)

| id | files changed | FIXED or OPEN + reason |
|---|---|---|
| B1 | 14 | FIXED: 14.5 80-smoke and the exposure test use the plan test (no Kong target, default 404); backend Done uses target health |
| B2 | 14, 16 | FIXED: job task definitions are in `jobs`, service and drill ones in `app` (third set replaces the fix text) |
| B3 | 14, 16 | FIXED: stack order, state keys, contents of core/edge/jobs/app, infra-prod takes no digest, demo and destroy order |
| B4 | 14, 16 | FIXED: zone and certificates in dns-prod, alias records in core, cutover without the WAF rate rule |
| B5 | 15, 16 | FIXED: three image variables, per-apply override, roll back all changed services and `jobs`, schema image file |
| B6 | 14, 15, 16 | FIXED: `_deploy` contract, `deploy-prod` and `deploy-demo`, "no in-place deploy" removed |
| B9 | 14, 15 | FIXED: smoke check in 15.6; see open point 1 |
| B10 | 14, 16 | FIXED: first prod deploy steps, `ops-prod` actions, new ticket named |
| M2 | 14 | FIXED: `deploy-prod` = `jobs`, migrate, `app` |
| M4 | 14 | FIXED: 14.3 says row names are groups and names the `ci.yml` jobs |
| M9 | 14 | FIXED: fallback listener in core, `demo_allowed_cidrs`, port 443, demo only |
| M10 | 14 | FIXED: sizes link to 07 7.0, cost to 02 2.5 (fuse keys are not in 14) |
| M12 | 14, 15 | FIXED: report holds digests and git sha; `new` takes its run id |
| M13 | 15 | FIXED: E8-T9 decides tool and trust policy (UNCONFIRMED) |
| M14 | 15, 16 | FIXED: `weekly-digest` workflow, role and fail rule; see open point 2 |
| M16 | 14, 16 | FIXED: 14.5 row 0, 16.2, 16.4 steps 2 and 3 |
| M17 | 16 | FIXED: log groups in core row, new bootstrap row and weekly job row |
| M18 | 16 | FIXED: Transaction Search in the new bootstrap row, both accounts (09:158 is group b) |
| M19 | 16 | FIXED: CloudFront logs in the edge row, bucket in core |
| M25 | 14, 15 | FIXED: E8-T10 decides objects and pass rule |
| M26 | 14, 15 | FIXED: E7-T24 defines the switch as code |
| M27 | 16 | FIXED: write-only arguments in prod (ASSUMPTION; see open point 3) |
| M28 | 14, 15, 16 | FIXED: PRIMARY COMPLETED with this revision; `skip_destroy = true` |
| M29 | 14, 16 | FIXED: EventBridge daily (ASSUMPTION), SNS, image of the last migration |
| M31 | 14, 16 | FIXED: env-down deregisters by family; sweep ignores INACTIVE |

Also in 15.5: the Kong alarm row now counts `HTTPCode_ELB_5XX` of the internal ALB too (M24).

## Changed anchors
None. No heading changed.

## Open points (marked ASSUMPTION or for the boss)
1. Smoke check after `kong` cannot pass on the first prod deploy (no `api` yet). 15.6: it runs after `api` only on that deploy.
2. `weekly-digest` role: `plan-ro` plus `ecr:StartImageScan`. That is a write on a read-only role; 08 (group b) has no row for it.
3. Prod secret values as write-only arguments; E7-T21 must prove it.
4. No decision says which run does the cutover. 14.4.1: a second `infra-prod` run with a cutover variable.
5. `_deploy` scope "one service" or `spa` runs no `jobs` and no migrate. Rollback puts `jobs` last.
6. `40-migrate-seed` applies the `jobs` stack.

## Second pass (four decided facts)
| id | files changed | FIXED or OPEN + reason |
|---|---|---|
| S1 DB roles of ops jobs | 05, 08, 14, 16 | FIXED: 5.4 holds the roles; 08 IAM rows agree; 14 and 16 link |
| S2 fuse key names | 08 | FIXED: "(names ASSUMPTION)" removed |
| S3 `plan-ro` scan grant | 08 | FIXED: `ecr:StartImageScan` (ASSUMPTION); closes open point 2 |
| S4 smoke user in demo | 15 | FIXED: demo uses the `80-smoke` firm user; tenant `smoke` is prod only (ASSUMPTION) |
