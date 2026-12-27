# Ticket map before to after, v3.3 (2026-12-27)

Source: `ticket-order.md` (binding) and decision-v3.3.md 10c. "Before" = the key at commit 7449ce2. Every key not listed is unchanged: E0, E1, E2-T1 to T13, E3, E4, E5, E6, E7-T1, E7-T7, E8-T1 to T7, E8-T10 is listed.
Total: 111 before, minus 1 removed, plus 8 new, plus 1 `jobs` ticket, plus 2 from the split = 121.

## 1. Moved, removed and split tickets
| Before | After | Issue | Title |
|---|---|---|---|
| E7-T2 | removed | #364 | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins |
| E7-T3 | E7-T2 | #365 | Spike: Lambda and EventBridge inside the AWS free plan |
| E7-T4 | E7-T3 | #366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets |
| E7-T5 | E7-T6 | #367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM |
| E7-T6 | E7-T5 | #363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka |
| E7-T8 | E7-T9 | #368 | Terraform app: one ECS service, kong/api/worker task, ALB |
| E7-T9 | E7-T10 | #369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client |
| E7-T10 | E7-T11 | #370 | env-up workflows 1a-1g: preflight to frontend and smoke hook |
| E7-T11 | E7-T13 | #372 | env-down and sweep: destroy in order, prove zero leftovers |
| E7-T12 | E7-T14 | #207 | Structured JSON logging with redaction processor |
| E7-T13 | E7-T15 | #436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) |
| E7-T14 | E7-T16 | #417 | Add release gate, eval-run workflow and deterministic CI gate |
| E7-T15 | E7-T17 | #373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E7-T16 | E7-T18 | #371 | Release and rollback: tagged release, task-definition rollback |
| E7-T17 | E7-T19 | #403 | Erasure ledger, erase_subject, proof and drill |
| E7-T18 | E7-T20 | #404 | reindex-drill and erasure-drill workflows |
| E7-T19 | E8-T8 | none yet | Replay erasures from S3 after a database restore |
| E7-T20 | E8-T9 | none yet | Create the prod AWS account stack and block destroy tools |
| E7-T21 | E8-T11 | none yet | Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey |
| E7-T22 | E8-T13 | none yet | Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor |
| E7-T23 | E8-T19 | none yet | Prod edge: own domain, HTTPS to the origin and a WAF rate rule |
| E7-T24 | E8-T20 | none yet | Add the restore drill: point-in-time restore and erasure replay |
| E8-T8 | E8-T14 | none yet | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling |
| E8-T9 | E8-T16 | none yet | Add the deploy-prod workflow with approval and alarm rollback |
| E8-T10 | E8-T22 | none yet | Load test prod with a stub OpenAI, a task kill and a Valkey failover |

E8-T9 is split. The file moves to E8-T16 (part b). Parts (a) and (c) are the new files E8-T15 and E8-T17. An old mention of E8-T9 becomes:
E8-T15 when it is about copy, compare, sign or verify of images; E8-T17 when it is about the weekly digest job; E8-T16 in every other case.

Removed ticket E7-T2: delete the file. Publish step: rename issue #364 to `[Removed] Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins`.
Its `X-FA-*` strip test goes to E2-T14.

## 2. New tickets (no issue yet)
| Label | Key | Size | Title | Depends on | File name |
|---|---|---|---|---|---|
| NEW-A | E2-T14 | M | Add the api edge middleware: header strip, body limit, fuse, request id | E2-T9, E2-T12 | E2-T14-api-edge-middleware.md |
| NEW-B | E7-T4 | M | Add terraform/github and the scheduled drift workflow | E7-T3 | E7-T4-terraform-github-and-drift.md |
| jobs | E7-T8 | M | Terraform jobs: task definitions for run-task jobs | E7-T6, E7-T7 | E7-T8-terraform-jobs-stack.md |
| NEW-F | E7-T12 | M | Add jobs schema-check with a committed schema fingerprint | E7-T6, E7-T8, E7-T11 | E7-T12-jobs-schema-check.md |
| NEW-D | E8-T10 | S | Terraform dns-prod: zone and certificates | E8-T9 | E8-T10-terraform-dns-prod.md |
| NEW-E | E8-T12 | M | Add the infra-prod workflow with approval | E8-T11, E8-T10 | E8-T12-infra-prod-workflow.md |
| E8-T9 (a) | E8-T15 | M | Promote images to prod: copy by digest, compare, sign, verify | E7-T16, E8-T9 | E8-T15-promote-images-to-prod.md |
| E8-T9 (c) | E8-T17 | S | Add the weekly-digest job: rescan deployed images, check that digests exist | E8-T16 | E8-T17-weekly-digest-job.md |
| NEW-H | E8-T18 | M | Add ops-prod: first prod tenants, users and corpus | E7-T8, E8-T16, E4-T2 | E8-T18-ops-prod-tenants-users-corpus.md |
| NEW-G | E8-T21 | S | Sync Langfuse datasets, score configs and model prices from git | E2-T13, E8-T11, E8-T12 | E8-T21-langfuse-sync.md |
| NEW-C | E8-T23 | M | Add the kustomize base and the kind CI job | E2-T2, E2-T8, E4-T7, E7-T7 | E8-T23-kustomize-base-and-kind-job.md |

## 3. depends_on after the change (all E7, all E8, and changed tickets elsewhere; new keys)
`+` = added now. The rest is the old list with new keys.
| Key | depends_on |
|---|---|
| E2-T14 | E2-T9, E2-T12 |
| E5-T10 | E5-T9, E1-T7, E1-T8, +E4-T10 |
| E7-T1 | none |
| E7-T2 | none |
| E7-T3 | E0-T13 |
| E7-T4 | E7-T3 |
| E7-T5 | E0-T13, E7-T3 |
| E7-T6 | E7-T3 |
| E7-T7 | E2-T2 (old E7-T2 removed) |
| E7-T8 | E7-T6, E7-T7 |
| E7-T9 | E7-T6, E7-T7, +E2-T14 |
| E7-T10 | E7-T9, E7-T1 |
| E7-T11 | E7-T10, +E7-T8 |
| E7-T12 | E7-T6, E7-T8, E7-T11 |
| E7-T13 | E7-T11 |
| E7-T14 | +E2-T14 |
| E7-T15 | E7-T11, E7-T13, E2-T9, E1-T4, E4-T2, E5-T2, E6-T1, E6-T2, E3-T2, E3-T4, E0-T8, E7-T14, +E2-T14 |
| E7-T16 | E5-T10, E7-T11 |
| E7-T17 | E7-T13, E7-T2 |
| E7-T18 | E7-T11, +E7-T12, +E7-T16 |
| E7-T19 | E4-T9, E1-T3, E7-T6, E4-T7 |
| E7-T20 | E7-T11, E1-T10, E7-T19 |
| E8-T1 | none |
| E8-T2 | E8-T1, E7-T9 |
| E8-T3 | E7-T14, E7-T9 |
| E8-T4 | E8-T3 |
| E8-T5 | E0-T8 |
| E8-T6 | E2-T11, E7-T13 |
| E8-T7 | E1-T3, E1-T4, E1-T5 |
| E8-T8 | E7-T19 |
| E8-T9 | E7-T3, E7-T13, +E7-T4 |
| E8-T10 | E8-T9 |
| E8-T11 | E7-T6, E8-T9 |
| E8-T12 | E8-T11, E8-T10 |
| E8-T13 | E7-T9, E8-T11, +E7-T7, +E8-T3, +E8-T10, +E8-T12 |
| E8-T14 | E8-T4, E8-T5, E8-T13 |
| E8-T15 | E7-T16, E8-T9 |
| E8-T16 | E7-T18, E8-T13, E8-T4, E8-T14, +E8-T15, +E8-T12, +E7-T12 |
| E8-T17 | E8-T16 |
| E8-T18 | E7-T8, E8-T16, E4-T2 |
| E8-T19 | E7-T10, E8-T13, +E8-T16, +E8-T18 |
| E8-T20 | E8-T11, E8-T13, E8-T8, +E8-T18 |
| E8-T21 | E2-T13, E8-T11, E8-T12 |
| E8-T22 | E8-T19, E8-T16, E2-T10, E2-T11, E2-T12 |
| E8-T23 | E2-T2, E2-T8, E4-T7, E7-T7 |

Epic `depends_on`: E8 gets +E2 and +E7. E7 gets +E3, +E4, +E5, +E6 (its tickets already need them). E5 gets +E4 (E5-T10 needs E4-T10).

## 4. Decisions with reasons
- **`jobs` is its own ticket.** Old E7-T5 is a full M and now also gets both ALBs and the listeners. The jobs need the `fa-kong` image for the sidecar, so the place is directly after the Kong ticket.
- **No ticket moved to repair a dependency.** The order of ticket-order.md has no contradiction.
- **NEW-G stays a ticket, size S.** Only `langfuse_sync.py` is left. It has no common code, run role or secret with `ops-prod`, so it is not merged. `cognito_user.py` goes to NEW-H (E8-T18).
- **Dependencies added beyond 10c,** each from a rule in rules.md, third set: E7-T11 on E7-T8 (env-up applies `jobs`); E7-T18 on E7-T12 and E7-T16 (`_deploy` runs `schema-check` and needs a green gate report); E8-T9 on E7-T4 (it extends the drift workflow); E8-T19 on E8-T18 (cutover comes after tenants, users, corpus and baseline); E8-T20 on E8-T18 (`restore` is an action of `ops-prod`).
- **`index-flip`.** The third set puts this `ops-prod` action with the reindex ticket (E7-T20), but `ops-prod.yml` starts in E8-T18. So E7-T20 builds the job and the demo drill, and E8-T18 adds the `index-flip` action to the workflow. Part 2 writes it so.
- **Smoke tenant.** E8-T16 checks its smoke step with the demo user through `deploy-demo`; the prod smoke tenant comes with E8-T18, before the first `deploy-prod` with scope `all`. Part 2 writes it so.
